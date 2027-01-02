import importlib.util
import json
from pathlib import Path

from src.arena.schemas.protocol import Wire
from ..combat import initial
from ..ws_hub import Hub, Peer
from .test_arena import Memory, state, event, picture


def engine():
    path = Path("src/arena/engine_rust/target/debug/libarena_engine.so")
    spec = importlib.util.spec_from_file_location("arena_engine", path)
    return importlib.util.module_from_spec(spec)


def setup():
    s = state()
    t = s.tokens[0]
    t.vision_m = 0.5
    s.tokens.append(
        t.model_copy(
            update={
                "id": "other",
                "controller_id": "3",
                "center": t.center.model_copy(update={"x": 450}),
            }
        )
    )
    store = Memory()
    store.write("e", None, initial(s))
    store.upload("e", "m", picture())
    return store


def hub(store):
    return Hub(
        store,
        lambda uid, c: (uid, "mestre" if uid == 1 else "jogador"),
        engine(),
        "hidden",
    )


def read(h, uid, target=None):
    return h.snapshot("e", Peer(uid, target))["payload"]["data"]


def test_reconnect_isolation():
    store = setup()
    first = read(hub(store), 2)["explored"]
    assert first
    store.row["state"]["tokens"][0]["center"]["x"] = 240
    view = read(hub(store), 2)
    assert len(view["explored"]) > len(first)
    assert all(poly in view["explored"] for poly in first)
    assert read(hub(store), 2) == view
    assert all(
        point["x"] > 400 for poly in read(hub(store), 3)["explored"] for point in poly
    )
    assert not read(hub(store), 4)["explored"]
    assert not read(hub(store), 1, "secret")["explored"]
    assert not any(poly in first for poly in read(hub(store), 1, "hero")["explored"])
    assert not store.row["state"]["explored"]
    assert "secret" not in json.dumps(view)
    store.row["state"]["map"]["map_id"] = "other"
    assert not any(poly in first for poly in read(hub(store), 2)["explored"])


def test_full_crop_rust():
    store = setup()
    h = hub(store)
    h.apply(
        "e",
        Peer(1),
        Wire.validate_python(
            event("MAP_CONFIG_UPDATE", data=store.row["state"]["map"])
        ),
    )
    original = h.engine.call

    def inspect(fn, s, arg):
        assert s.map.grid.crop_box.model_dump() == dict(
            left=0, top=0, right=640, bottom=640
        )
        return original(fn, s, arg)

    h.engine.call = inspect
    assert read(h, 2)["explored"]


def test_socket_restore():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from ..api import router

    store = setup()
    app = FastAPI()
    app.include_router(
        router(
            store,
            lambda req, c: (int(req.cookies["user"]), "jogador"),
            engine(),
            "http://testserver",
        )
    )
    with TestClient(app) as client:

        def reconnect(uid):
            with client.websocket_connect(
                "/app/arena/ws/e",
                headers={"cookie": f"user={uid}", "origin": "http://testserver"},
            ) as ws:
                msg = ws.receive_json()
                assert msg["type"] == "STATE_SNAPSHOT"
                return msg["payload"]["data"]["explored"]

        first = reconnect(2)
        store.row["state"]["tokens"][0]["center"]["x"] = 240
        second = reconnect(2)
        assert first and len(second) > len(first) and all(p in second for p in first)
        assert not any(p in second for p in reconnect(3))
        store.row["state"]["tokens"][0]["controller_id"] = "3"
        assert reconnect(2) == []


def test_combined_and_token_views():
    store = setup()
    store.row["state"]["tokens"][-1]["controller_id"] = "2"
    h = hub(store)
    combined = read(h, 2)["explored"]
    hero = read(h, 1, "hero")["explored"]
    other = read(h, 1, "other")["explored"]
    assert hero and other
    assert all(poly in combined for poly in hero + other)
    assert all(poly not in hero for poly in other)
    assert read(hub(store), 1, "hero")["explored"] == hero
    assert read(hub(store), 3)["explored"] == []


def test_dark_reconnect():
    store = setup()
    state = store.row["state"]
    hero = state["tokens"][0]
    state["tokens"].extend(
        [
            dict(hero, id="ally", center=dict(x=250, y=40)),
            dict(hero, id="enemy", controller_id="4", center=dict(x=52, y=40)),
        ]
    )
    for uid, target, count in [(1, "hero", 96), (2, None, 192), (3, None, 96)]:
        h = hub(store)
        light = read(h, uid, target)
        assert ("enemy" in str(light["tokens"])) == (uid != 3)
        store.row["state"]["map"]["ambient"] = 0
        dark = read(h, uid, target)
        assert h.view(store.row, Peer(uid, target))[1] == []
        restored = read(hub(store), uid, target)
        store.row["state"]["map"]["ambient"] = 1
        again = read(hub(store), uid, target)
        views = [light, dark, restored, again]
        print(uid, target, [len(v["explored"]) for v in views])
        assert len(light["explored"]) == count
        assert all(v["explored"] == light["explored"] for v in views)
        assert "enemy" not in str(dark) and restored == dark
        assert again == light
        assert all(
            (p["x"] > 400) == (uid == 3) for poly in dark["explored"] for p in poly
        )
