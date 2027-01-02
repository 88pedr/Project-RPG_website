import asyncio
import secrets
import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from starlette.concurrency import run_in_threadpool as run
from src.arena.schemas import protocol as p
from .combat import polygon_adapter, Rust, perspective, mutate, roll
from .maps import decode


def envelope(key, kind, data, rev, event=None):
    return dict(
        type=kind,
        encounter_id=key,
        payload=dict(
            version=1, event_id=event or secrets.token_hex(16), revision=rev, data=data
        ),
    )


@dataclass(eq=False)
class Peer:
    socket: object
    target: str | None = None
    rev: int = 0


def visible(point, polys):
    if polys is None:
        return True
    for poly in polys:
        inside = False
        for a, b in zip(poly, poly[1:] + poly[:1]):
            if (a.y > point.y) != (b.y > point.y) and point.x < (b.x - a.x) * (
                point.y - a.y
            ) / (b.y - a.y) + a.x:
                inside = not inside
        if inside:
            return True
    return False


class Hub:
    def __init__(self, store, auth, module, hp):
        self.store, self.auth, self.engine, self.hp = store, auth, Rust(module), hp
        self.rooms = defaultdict(set)
        self.locks = defaultdict(asyncio.Lock)

    def view(self, row, peer):
        uid, role = self.auth(peer.socket, row["campaign"])
        master = role == "mestre"
        if not master:
            peer.target = None
        s = p.EncounterState.model_validate(row["state"])
        projected, mask = perspective(
            s, None if master else str(uid), peer.target, self.hp, self.engine
        )
        if mask is None:
            peer.rev = row["revision"]
        else:
            name = f"{uid}:{peer.target or ''}"
            # Never use remembered territory as current line of sight.
            box = s.map.grid.crop_box
            scope = json.dumps(
                [
                    "public-light-v2",
                    row["campaign"],
                    name,
                    s.map.map_id,
                    box.model_dump() if box else None,
                ],
                sort_keys=True,
            )
            memory = row.setdefault("exploration", {})
            previous = memory.get(scope, [])
            if mask:
                # JSON doubles may change by one ulp after a MySQL round trip.
                polygons = {}
                for poly in previous + [
                    [v.model_dump() for v in segment] for segment in mask
                ]:
                    coords = tuple((round(v["x"], 6), round(v["y"], 6)) for v in poly)
                    polygons[coords] = [dict(x=x, y=y) for x, y in coords]
                previous = list(polygons.values())
                memory[scope] = previous
            # Empty current sight still permits recall while the source is authorized.
            if mask or (
                previous
                and self.engine.module
                and any(
                    t.layer != "gm_only"
                    and (
                        t.id == peer.target
                        if peer.target
                        else t.controller_id == str(uid)
                    )
                    for t in s.tokens
                )
            ):
                projected.explored = [
                    polygon_adapter.validate_python(poly) for poly in previous
                ]
            digest = hashlib.sha256(
                json.dumps(projected.model_dump(), sort_keys=True).encode()
            ).hexdigest()
            old, rev = row["views"].get(name, (digest, 0))
            peer.rev = rev + int(old != digest)
            row["views"][name] = [digest, peer.rev]
        return projected, mask

    def persist(self, key, row):
        row["serial"] += 1
        if not self.store.write(key, row["serial"] - 1, row):
            raise RuntimeError("conflict")

    def snapshot(self, key, peer):
        row = self.store.read(key)
        before = row["views"].copy()
        view, _ = self.view(row, peer)
        if before != row["views"]:
            self.persist(key, row)
        return envelope(key, "STATE_SNAPSHOT", view.model_dump(), peer.rev)

    def apply(self, key, peer, msg):
        row = self.store.read(key)
        uid, role = self.auth(peer.socket, row["campaign"])
        master = role == "mestre"
        kind, h = msg.type, msg.payload
        d = h.data
        if msg.encounter_id != key:
            raise PermissionError
        if kind == "MAP_CONFIG_UPDATE" and row["state"] is None and master:
            peer.rev = row["revision"]
        else:
            current, mask = self.view(row, peer)
        if kind in ("RESYNC", "VIEW_AS"):
            if kind == "VIEW_AS":
                if not master:
                    raise PermissionError
                if d.token_id and d.token_id not in {
                    t["id"] for t in row["state"]["tokens"] if t["layer"] != "gm_only"
                }:
                    raise ValueError
                peer.target = d.token_id
            return "snapshot", None
        if peer.target:
            raise PermissionError
        if not master:
            if kind == "TOKEN_MOVE":
                allowed = {t.id for t in current.tokens if t.controller_id == str(uid)}
                if (
                    d.token_id not in allowed
                    or not current.initiative
                    or current.initiative[current.turn].token_id != d.token_id
                    or any(
                        layer["id"] == "tokens" and layer["locked"]
                        for layer in row["state"]["layers"]
                    )
                ):
                    raise PermissionError
            elif kind == "DICE_REQUEST":
                if d.secret_gm:
                    raise PermissionError
            elif kind in ("PING_MAP", "AOE_TEMPLATE_PREVIEW"):
                if not visible(d.origin if kind == "AOE_TEMPLATE_PREVIEW" else d, mask):
                    raise PermissionError
            else:
                raise PermissionError
        ident = f"{uid}:{h.event_id}"
        digest = hashlib.sha256(msg.model_dump_json().encode()).hexdigest()
        if ident in row["seen"]:
            previous = row["seen"][ident]
            if previous["digest"] != digest:
                raise ValueError
            if "roll" in previous:
                return "replay", row["history"][previous["roll"]]
            return "snapshot", None
        if peer.rev != h.revision:
            raise RuntimeError("conflict")
        if kind in ("PING_MAP", "GM_FOCUS_CAMERA", "AOE_TEMPLATE_PREVIEW"):
            if kind == "AOE_TEMPLATE_PREVIEW":
                self.engine.call("aoe", current, d.model_dump())
            return kind, d
        if kind == "DICE_REQUEST":
            result = roll(d)
            row["history"].append(result.model_dump())
            out = "DICE_ROLL_3D", result
        else:
            if kind == "UNDO":
                if not row["undo"]:
                    raise ValueError
                row["state"] = row["undo"].pop()
            else:
                if kind == "MAP_CONFIG_UPDATE":
                    im = decode(self.store.image(key, d.map_id))
                    box = d.grid.crop_box
                    if not box:
                        d.grid.crop_box = p.Box(
                            left=0, top=0, right=im.width, bottom=im.height
                        )
                    if box and (box.right > im.width or box.bottom > im.height):
                        raise ValueError
                if row["state"] is None:
                    new = p.EncounterState(
                        campaign_id=row["campaign"], map=d, tokens=[], layers=[]
                    )
                else:
                    s = p.EncounterState.model_validate(row["state"])
                    new = mutate(s, kind, d, self.engine)
                    row["undo"] = (row["undo"] + [row["state"]])[-p.UNDO_LIMIT :]
                row["state"] = new.model_dump()
            row["revision"] += 1
            out = "broadcast", None
        row["seen"][ident] = {"digest": digest}
        if kind == "DICE_REQUEST":
            row["seen"][ident]["roll"] = len(row["history"]) - 1
        self.persist(key, row)
        return out

    async def send(self, peer, packet):
        await asyncio.wait_for(peer.socket.send_json(packet), 3)

    async def dispatch(self, key, peer, msg):
        kind, data = await run(self.apply, key, peer, msg)
        if kind in ("snapshot", "replay"):
            packet = await run(self.snapshot, key, peer)
            if kind == "replay":
                packet = envelope(key, "DICE_ROLL_3D", data, peer.rev)
            packet["payload"]["event_id"] = msg.payload.event_id
            await self.send(peer, packet)
            return
        for dest in set(self.rooms[key]) | {peer}:
            try:
                previous = dest.rev
                if kind == "broadcast":
                    packet = await run(self.snapshot, key, dest)
                    if previous == dest.rev and dest is not peer:
                        continue
                else:
                    row = await run(self.store.read, key)
                    _, mask = await run(self.view, row, dest)
                    if kind == "DICE_ROLL_3D":
                        if data.secret_gm and mask is not None:
                            continue
                    elif not visible(
                        data.origin if kind == "AOE_TEMPLATE_PREVIEW" else data, mask
                    ):
                        continue
                    packet = envelope(key, kind, data.model_dump(), dest.rev)
                if dest is peer:
                    packet["payload"]["event_id"] = msg.payload.event_id
                await self.send(dest, packet)
            except Exception:
                self.rooms[key].discard(dest)
                if dest is peer:
                    raise
                try:
                    await dest.socket.close(1008)
                except Exception:
                    pass
