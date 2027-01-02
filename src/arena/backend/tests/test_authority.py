import json
import pytest
from src.arena.schemas import protocol as p
from ..combat import Rust, mutate
from ..ws_hub import Peer
from .test_exploration import setup, hub, read, engine
from .test_arena import event, state


@pytest.mark.parametrize("dash", [False, True])
@pytest.mark.parametrize(
    "extra,case,ok",
    [
        (0, "exact", True),
        (5e-10, "half", True),
        (2e-9, "outside", False),
        (0, "wall", False),
        (0, "missing", False),
    ],
)
def test_budget(dash, extra, case, ok):
    s = state()
    t = s.tokens[0]
    t.movement_m = 2
    t.dash_m = 3
    t.spent_m = 1
    if case == "missing":
        if dash:
            t.dash_m = None
        else:
            t.movement_m = None
    if case == "wall":
        s.walls = [p.WallSegment(id="w", a=dict(x=80, y=0), b=dict(x=80, y=100))]
    d = p.Move(
        token_id="hero",
        dash=dash,
        waypoints=[dict(x=40 + 64 * (1 + dash + extra), y=40)],
    )
    rust = Rust(engine())
    result = rust.call("movement", s, d.model_dump())
    assert result["allowed"] is ok
    before = s.model_dump()
    if ok:
        moved = mutate(s, "TOKEN_MOVE", d, rust).tokens[0]
        assert moved.spent_m == 1 + result["cost_m"] and result["remaining_m"] == 0
    else:
        with pytest.raises(ValueError):
            mutate(s, "TOKEN_MOVE", d, rust)
        assert s.model_dump() == before


def test_private_target():
    h = hub(setup())
    for uid in (1, 2):
        with pytest.raises((ValueError, PermissionError)):
            h.apply(
                "e",
                Peer(uid),
                p.Wire.validate_python(event("VIEW_AS", data={"token_id": "secret"})),
            )


@pytest.mark.parametrize("uid,target", [(1, "hero"), (2, None), (3, None)])
def test_private_lights(uid, target):
    snapshots = []
    for radius, x in [(None, 40), (5, 40), (0, 40), (5, 450)]:
        store = setup()
        s = store.row["state"]
        s["tokens"].append(dict(s["tokens"][0], id="ally", center=dict(x=250, y=40)))
        s["tokens"].append(
            dict(s["tokens"][0], id="enemy", controller_id="4", center=dict(x=52, y=40))
        )
        s["map"]["ambient"] = 0
        s["tokens"][1]["center"]["x"] = x
        if radius is not None:
            s["lights"] = [
                dict(id="private", token_id="secret", bright_m=radius, dim_m=radius)
            ]
        assert len(read(hub(store), 1)["lights"]) == len(s["lights"])
        h = hub(store)
        v, mask = h.view(store.row, Peer(uid, target))
        assert not mask and not v.explored and "secret" not in v.model_dump_json()
        assert "enemy" not in v.model_dump_json()
        snapshots.append(v.model_dump())
        if uid != 1:
            ping = p.Wire.validate_python(
                event("PING_MAP", data=dict(x=52 if uid == 2 else 455, y=40))
            )
            with pytest.raises(PermissionError):
                h.apply("e", Peer(uid), ping)
            assert not store.row["history"]
        store.row["state"]["map"]["ambient"] = 1
        first = read(h, uid, target)
        assert first["explored"] and read(hub(store), uid, target) == first
        snapshots.append(first)
        store.row["state"]["map"]["ambient"] = 0
        store.row["state"]["lights"] = [
            dict(id="public", center=dict(x=40, y=40), bright_m=10, dim_m=10)
        ]
        assert h.view(store.row, Peer(uid, target))[1]
    assert snapshots == snapshots[:2] * 4


def test_legacy():
    store = setup()
    store.row["state"]["map"]["ambient"] = 0
    key = json.dumps(["c", "2:", "m", None])
    store.row["exploration"] = {
        key: [[{"x": 1, "y": 1}, {"x": 2, "y": 2}, {"x": 3, "y": 1}]]
    }
    assert not read(hub(store), 2)["explored"]
    assert store.row["exploration"][key]


@pytest.mark.parametrize(
    "override",
    [
        dict(allowed=1),
        dict(cost_m=float("inf")),
        dict(cost_m="1"),
        dict(remaining_m=-1),
        dict(cost_m=-1),
        None,
    ],
)
def test_fail_closed(override):
    from unittest.mock import Mock

    s = state()
    s.tokens[0].movement_m = 3
    before = s.model_dump()
    rust = Rust(None)
    if override:
        rust.call = Mock(
            return_value=dict(allowed=True, remaining_m=2, cost_m=1, distance_m=1)
            | override
        )
    with pytest.raises((ValueError, RuntimeError)):
        mutate(
            s,
            "TOKEN_MOVE",
            p.Move(token_id="hero", waypoints=[dict(x=104, y=40)]),
            rust,
        )
    assert before == s.model_dump()
