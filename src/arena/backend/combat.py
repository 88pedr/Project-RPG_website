from typing import Annotated
from pydantic import Field, TypeAdapter, FiniteFloat
import secrets
import json
from src.arena.schemas import protocol as p


def initial(state=None, campaign=None):
    return dict(
        serial=0,
        revision=0,
        campaign=state.campaign_id if state else campaign,
        state=state.model_dump() if state else None,
        undo=[],
        seen={},
        history=[],
        views={},
    )


def roll(req):
    values = [secrets.randbelow(req.faces) + 1 for _ in range(req.count)]
    return p.DiceRollEvent(
        **req.model_dump(),
        results=values,
        total=sum(values) + req.modifier,
        physics_seed=secrets.token_hex(16),
    )


def public_token(t, owner, mode):
    if owner and t.controller_id == owner:
        return t
    hp = t.resources.get("hp")
    ratio = hp.current / hp.maximum if hp and hp.maximum else 0
    return p.TokenState(
        id=t.id,
        name=t.name,
        center=t.center,
        size=t.size,
        border=t.border,
        zoom=t.zoom,
        aura_m=t.aura_m,
        hp_mode=mode,
        resources={"hp": hp} if hp and mode == "exact" else {},
        hp_ratio=ratio if mode == "bar_only" else None,
        hp_description=("caído" if not ratio else "ferido" if ratio < 1 else "ileso")
        if mode == "descriptive"
        else None,
    )


def project(s, owner, mode, visible, explored=None):
    tokens = [
        public_token(t, owner, mode)
        for t in s.tokens
        if t.layer != "gm_only" and t.id in visible
    ]
    ids = {t.id for t in tokens}
    order = [i for i in s.initiative if i.token_id in ids]
    active = s.initiative[s.turn] if s.initiative else None
    if active not in order:
        order = []
    return p.EncounterState(
        campaign_id=s.campaign_id,
        map=s.map,
        tokens=tokens,
        layers=[layer for layer in s.layers if layer.id != "gm_only" and layer.visible],
        initiative=order,
        turn=order.index(active) if order else 0,
        round=s.round,
        explored=explored or [],
    )


class Rust:
    def __init__(self, module):
        self.module = module

    def call(self, fn, state, arg):
        if not self.module:
            raise RuntimeError("engine unavailable")
        result = json.loads(
            getattr(self.module, fn)(state.model_dump_json(), json.dumps(arg))
        )
        if "error" in result:
            raise ValueError(fn)
        return result


distance = TypeAdapter(Annotated[FiniteFloat, Field(ge=0)])
polygon_adapter = p.TypeAdapter(p.Polygon)


def perspective(s, owner, target, mode, engine):
    if owner is None and target is None:
        return s, None
    ids = set()
    polygons = []
    sources = [
        t
        for t in s.tokens
        if t.layer != "gm_only"
        and (t.id == target if target else t.controller_id == owner)
    ]
    # Drop private anchors before calling native visibility, including VIEW_AS.
    private = {t.id for t in s.tokens if t.layer == "gm_only"}
    scene = s.model_copy(
        update={"lights": [lgt for lgt in s.lights if lgt.token_id not in private]}
    )
    for t in sources:
        ids.add(t.id)
        if engine.module:
            view = engine.call("visibility", scene, t.id)
            ids.update(view["token_ids"])
            for poly in view["visible"] + view["dim"]:
                # Ray intersections at zero can be a few ulps negative.
                for point in poly:
                    for axis in ("x", "y"):
                        if -1e-9 < point[axis] < 0:
                            point[axis] = 0
                polygons.append(polygon_adapter.validate_python(poly))
    if any(layer.id == "tokens" and not layer.visible for layer in s.layers):
        ids.clear()
    return project(
        s, sources[0].controller_id if target and sources else owner, mode, ids
    ), polygons


def mutate(s, kind, d, engine):
    tokens = {t.id: t for t in s.tokens}
    if kind == "TURN_NEXT":
        if not s.initiative:
            raise ValueError("empty")
        old = tokens[s.initiative[s.turn].token_id]
        old.conditions = [
            c.model_copy(update={"rounds_left": c.rounds_left - 1})
            for c in old.conditions
            if c.rounds_left > 1
        ]
        s.turn = (s.turn + 1) % len(s.initiative)
        if not s.turn:
            s.round += 1
        tokens[s.initiative[s.turn].token_id].spent_m = 0
    elif kind == "TURN_SET_INITIATIVE":
        s.initiative = d.entries
        s.turn = 0
    elif kind == "TOKEN_CREATE":
        if d.hp_mode != "exact":
            raise ValueError("canonical")
        s.tokens.append(d)
    elif kind == "TOKEN_UPDATE_VITALS":
        tokens[d.token_id].resources.update(d.resources)
    elif kind == "TOKEN_CONDITION_UPDATE":
        tokens[d.token_id].conditions = d.conditions
    elif kind == "LAYER_UPDATE":
        s.layers = [layer for layer in s.layers if layer.id != d.id] + [d]
    elif kind == "WALL_OR_LIGHT_UPDATE":
        s.walls, s.lights, s.terrain = d.walls, d.lights, d.terrain
    elif kind == "MAP_CONFIG_UPDATE":
        s.map = d
    elif kind == "TOKEN_MOVE":
        t = tokens[d.token_id]
        limit = t.dash_m if d.dash else t.movement_m
        if limit is None:
            raise ValueError("budget")
        result = engine.call("movement", s, d.model_dump())
        if not isinstance(result, dict) or result.get("allowed") is not True:
            raise ValueError("blocked")
        # Rust owns the budget tolerance. Validate the binding before mutation.
        cost = distance.validate_python(result.get("cost_m"), strict=True)
        distance.validate_python(result.get("remaining_m"), strict=True)
        distance.validate_python(result.get("distance_m"), strict=True)
        t.spent_m = distance.validate_python(t.spent_m + cost, strict=True)
        t.center = d.waypoints[-1]
    else:
        raise PermissionError
    return p.EncounterState.model_validate(s.model_dump())
