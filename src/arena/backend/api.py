import secrets
import json
from time import monotonic
from uuid import UUID
from fastapi import (
    APIRouter,
    Request,
    Response,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
)
from starlette.concurrency import run_in_threadpool as run
from src.arena.schemas import protocol as p
from . import maps
from .storage import MySQL
from .ws_hub import Hub, Peer, envelope
from .combat import initial, perspective


def authorize(request, campaign):
    from sessao import usuario_autenticado
    from ATLAS.backend.auth import membership

    # Membership must not reuse the connection's previously authenticated user.
    if hasattr(request.state, "atlas_user"):
        del request.state.atlas_user
    uid = usuario_autenticado(request)
    return uid, membership(UUID(campaign), uid)[1]


def site_router(connect, engine, origin, hp="hidden"):
    """Call during future integration after MySQL.install() in lifespan."""
    return router(MySQL(connect), authorize, engine, origin, hp)


def router(store, auth, engine, origin, hp="hidden"):
    api = APIRouter()
    hub = Hub(store, auth, engine, hp)
    tickets = {}
    base = "/app/arena/encounters"
    prefix = base + "/{encounter_id}"

    def access(req, key, master=False):
        if req.headers.get("origin", origin) != origin:
            raise HTTPException(403)
        try:
            row = store.read(key)
        except KeyError:
            raise HTTPException(404)
        uid, role = auth(req, row["campaign"])
        if master and role != "mestre":
            raise HTTPException(403)
        return row, uid, role

    @api.post(base, status_code=201)
    def create(request: Request, campaign_id: UUID):
        if (
            request.headers.get("origin") != origin
            or auth(request, str(campaign_id))[1] != "mestre"
        ):
            raise HTTPException(403)
        key = secrets.token_hex(16)
        store.write(key, None, initial(campaign=str(campaign_id)))
        return {"encounter_id": key}

    @api.get(prefix)
    async def get(request: Request, encounter_id: p.Id, response: Response):
        row, *_ = await run(access, request, encounter_id)
        if not row["state"]:
            raise HTTPException(409)
        response.headers["Cache-Control"] = "private, no-store"
        async with hub.locks[encounter_id]:
            return await run(hub.snapshot, encounter_id, Peer(request))

    @api.get(prefix + "/history")
    def history(request: Request, encounter_id: p.Id, response: Response):
        row, _, role = access(request, encounter_id)
        response.headers["Cache-Control"] = "private, no-store"
        return [d for d in row["history"] if role == "mestre" or not d["secret_gm"]]

    @api.post(prefix + "/map/analyze-ticket")
    async def ticket(request: Request, encounter_id: p.Id, response: Response):
        if request.headers.get("origin") != origin:
            raise HTTPException(403)
        _, uid, _ = await run(access, request, encounter_id, True)
        for k in list(tickets):
            if tickets[k][0] <= monotonic():
                tickets.pop(k)
        if len(tickets) >= 1024:
            raise HTTPException(429)
        token = secrets.token_urlsafe(32)
        tickets[token] = (
            monotonic() + 60,
            encounter_id,
            uid,
            request.cookies.get("mushoko_sessao"),
        )
        response.headers["Cache-Control"] = "private, no-store"
        return dict(ticket=token, expires_in=60)

    @api.post(prefix + "/map/upload", status_code=201)
    @api.post(prefix + "/map/analyze")
    @api.post("/api/arena/{encounter_id}/map/analyze")
    async def upload(request: Request, encounter_id: p.Id, response: Response):
        if request.headers.get("origin", origin) != origin:
            raise HTTPException(403)
        if request.url.path.startswith("/api/"):
            header = request.headers.get("authorization", "")
            item = (
                tickets.pop(header[7:], None) if header.startswith("Bearer ") else None
            )
            if not item or item[0] <= monotonic() or item[1] != encounter_id:
                raise HTTPException(401)
            request.cookies.clear()
            request.cookies["mushoko_sessao"] = item[3]
        elif request.headers.get("origin") != origin:
            raise HTTPException(403)
        _, uid, _ = await run(access, request, encounter_id, True)
        if request.url.path.startswith("/api/") and item[2] != uid:
            raise HTTPException(403)
        mime = request.headers.get("content-type", "").split(";")[0]
        if mime not in maps.FORMATS:
            raise HTTPException(415)
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw) + len(chunk) > maps.LIMIT:
                raise HTTPException(413)
            raw.extend(chunk)
        try:
            im = await run(maps.decode, bytes(raw), mime)
        except ValueError:
            raise HTTPException(422)
        mid = secrets.token_hex(16)
        await run(store.upload, encounter_id, mid, bytes(raw))
        response.headers["Cache-Control"] = "private, no-store"
        if request.url.path.endswith("/upload"):
            return dict(map_id=mid, width=im.width, height=im.height)
        return await run(maps.analyze, mid, im)

    @api.get(prefix + "/map/render")
    def render(request: Request, encounter_id: p.Id):
        row, uid, role = access(request, encounter_id)
        if not row["state"]:
            raise HTTPException(409)
        s = p.EncounterState.model_validate(row["state"])
        _, mask = perspective(
            s, None if role == "mestre" else str(uid), None, hp, hub.engine
        )
        raw = store.image(encounter_id, s.map.map_id)
        return Response(
            maps.render(raw, s.map.grid.crop_box, mask),
            media_type="image/webp",
            headers={"Cache-Control": "private, no-store"},
        )

    @api.put(prefix + "/map/apply")
    async def apply(request: Request, encounter_id: p.Id):
        if request.headers.get("origin") != origin:
            raise HTTPException(403)
        await run(access, request, encounter_id, True)
        try:
            body = bytearray()
            async for chunk in request.stream():
                if len(body) + len(chunk) > 65536:
                    raise HTTPException(413)
                body.extend(chunk)
            msg = p.Wire.validate_json(body)
            if msg.type != "MAP_CONFIG_UPDATE":
                raise ValueError

            class Adapter:
                state = request.state
                cookies = request.cookies

                async def send_json(self, data):
                    self.data = data

            reply = Adapter()
            async with hub.locks[encounter_id]:
                await hub.dispatch(encounter_id, Peer(reply), msg)
                return reply.data
        except (KeyError, ValueError):
            raise HTTPException(422)
        except PermissionError:
            raise HTTPException(403)
        except RuntimeError:
            raise HTTPException(409)

    @api.websocket("/app/arena/ws/{encounter_id}")
    async def socket(ws: WebSocket, encounter_id: p.Id):
        key = encounter_id
        peer = Peer(ws)
        try:
            if ws.headers.get("origin") != origin:
                raise PermissionError
            row, *_ = await run(access, ws, key)
            if not row["state"]:
                raise PermissionError
            async with hub.locks[key]:
                await ws.accept()
                await hub.send(peer, await run(hub.snapshot, key, peer))
                hub.rooms[key].add(peer)
            start, count = monotonic(), 0
            while True:
                raw = await ws.receive_text()
                if monotonic() - start >= 1:
                    start, count = monotonic(), 0
                count += 1
                if count > 30 or len(raw.encode()) > 65536:
                    await ws.close(1009)
                    return
                async with hub.locks[key]:
                    try:
                        packet = json.loads(raw)
                        if (
                            isinstance(packet, dict)
                            and isinstance(packet.get("payload"), dict)
                            and packet["payload"].get("version") != 1
                        ):
                            await ws.close(1002)
                            return
                        msg = p.Wire.validate_python(packet)
                        await hub.dispatch(key, peer, msg)
                        continue
                    except PermissionError:
                        code = "FORBIDDEN"
                    except (ValueError, KeyError):
                        code = "INVALID"
                    except RuntimeError as exc:
                        code = "STALE" if str(exc) == "conflict" else "UNAVAILABLE"
                    await hub.send(
                        peer, envelope(key, "ERROR", dict(code=code), peer.rev)
                    )
        except WebSocketDisconnect:
            pass
        except (PermissionError, HTTPException):
            await ws.close(1008)
        finally:
            if key in hub.rooms:
                hub.rooms[key].discard(peer)

    return api
