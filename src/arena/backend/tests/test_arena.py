from io import BytesIO
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Lock
import pytest
from PIL import Image, ImageDraw
from fastapi import FastAPI
from fastapi.testclient import TestClient
from ..maps import decode, analyze, render
from ..combat import project, mutate, roll
from ..api import router
from pathlib import Path
from src.arena.schemas.protocol import (
    TokenState,
    Point,
    Pool,
    Condition,
    EncounterState,
    MapConfig,
    GridConfig,
    InitiativeEntry,
    Empty,
    Roll,
    Wire,
    Move,
)


def picture(grid=True):
    im = Image.new("RGB", (640, 640), "white")
    if grid:
        draw = ImageDraw.Draw(im)
        for i in range(8, 640, 64):
            draw.line((i, 0, i, 639), 0)
            draw.line((0, i, 639, i), 0)
    out = BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


def test_grid():
    raw = picture()
    result = analyze("a", decode(raw, "image/png"))
    assert result.cell_size_px == 64 and abs(result.offset_x - 40) <= 1
    assert result.confidence > 0.6
    assert analyze("b", decode(picture(False), "image/png")).cell_size_px is None
    assert Image.open(BytesIO(render(raw, result.suggested_crop_box))).size == (
        576,
        576,
    )
    assert Image.open(BytesIO(raw)).size == (640, 640)


@pytest.mark.parametrize(
    "raw,mime",
    [(b"x", "image/png"), (picture(), "image/jpeg"), (picture(), "text/plain")],
)
def test_invalid(raw, mime):
    with pytest.raises(ValueError):
        decode(raw, mime)


def state():
    t = TokenState(
        id="hero",
        name="Hero",
        controller_id="2",
        center=Point(x=40, y=40),
        conditions=[Condition(id="slow", rounds_left=1)],
        resources={"hp": Pool(current=2, maximum=4)},
    )
    return EncounterState(
        campaign_id="c",
        map=MapConfig(map_id="m", grid=GridConfig(cell_size_px=64, meters_per_cell=1)),
        tokens=[t, t.model_copy(update=dict(id="secret", layer="gm_only"))],
        layers=[],
        initiative=[InitiativeEntry(token_id="hero", score=5)],
        gm_notes=["classified"],
    )


@pytest.mark.parametrize("mode", ["hidden", "exact", "bar_only", "descriptive"])
def test_privacy(mode):
    s = state()
    view = project(s, None, mode, {"hero", "secret"})
    assert "secret" not in view.model_dump_json() and not view.gm_notes
    assert ("hp" in view.tokens[0].resources) == (mode == "exact")


def test_round():
    s = state()
    mutate(s, "TURN_NEXT", Empty(), None)
    assert s.round == 2 and not s.tokens[0].conditions
    assert (
        roll(Roll(faces=6, count=2)).physics_seed
        != roll(Roll(faces=6, count=2)).physics_seed
    )


class Memory:
    def __init__(self):
        self.row = None
        self.lock = Lock()
        self.images = {}

    def read(self, key):
        return deepcopy(self.row)

    def write(self, key, rev, data):
        with self.lock:
            if self.row and rev != self.row["serial"]:
                return False
            self.row = deepcopy(data)
            return True

    def image(self, key, mid):
        return self.images[key, mid]

    def upload(self, key, mid, raw):
        self.images[key, mid] = raw


def event(kind, rev=0, data=None):
    return dict(
        type=kind,
        encounter_id="e",
        payload=dict(
            event_id="id" + kind + str(rev), revision=rev, version=1, data=data or {}
        ),
    )


def test_socket():
    store = Memory()
    app = FastAPI()
    app.include_router(
        router(
            store,
            lambda req, c: (
                int(req.cookies["user"]),
                "mestre" if req.cookies["user"] == "1" else "jogador",
            ),
            None,
            "http://testserver",
        )
    )
    from ..combat import initial

    store.write("e", 0, initial(state()))
    with TestClient(app, headers={"origin": "http://testserver"}) as client:

        def ws(uid):
            return client.websocket_connect(
                "/app/arena/ws/e",
                headers={"cookie": "user=" + uid, "origin": "http://testserver"},
            )

        with ws("1") as m, ws("2") as p:
            assert m.receive_json()["type"] == "STATE_SNAPSHOT"
            assert "classified" not in str(p.receive_json())
            p.send_json(event("TURN_NEXT"))
            assert p.receive_json()["payload"]["data"]["code"] == "FORBIDDEN"
            m.send_json(
                event("DICE_REQUEST", data=dict(faces=6, count=1, secret_gm=True))
            )
            assert m.receive_json()["type"] == "DICE_ROLL_3D"
            m.send_json(event("TURN_NEXT"))
            assert m.receive_json()["payload"]["data"]["round"] == 2
            assert p.receive_json()["type"] == "STATE_SNAPSHOT"
        with ws("1") as m:
            assert m.receive_json()["payload"]["revision"] == 1
            m.send_json(event("UNDO", 1))
            assert m.receive_json()["payload"]["data"]["round"] == 1


def test_maps():
    store = Memory()
    from ..combat import initial

    store.write("e", None, initial(campaign="c"))
    app = FastAPI()

    def auth(req, c):
        return (
            (1, "mestre")
            if req.cookies.get("mushoko_sessao") == "qa"
            else (2, "jogador")
        )

    app.include_router(router(store, auth, None, "http://testserver"))
    base = "/app/arena/encounters/e/map/"
    with TestClient(app, headers={"origin": "http://testserver"}) as client:
        assert client.post(base + "analyze-ticket").status_code == 403
        client.cookies.set("mushoko_sessao", "qa")
        ticket = client.post(base + "analyze-ticket").json()["ticket"]
        headers = {"content-type": "image/png"}
        assert (
            client.post(base + "analyze", content=b"no", headers=headers).status_code
            == 422
        )
        assert (
            client.post(
                base + "analyze", content=picture(), headers=headers
            ).status_code
            == 200
        )
        headers["authorization"] = "Bearer " + ticket
        client.cookies.clear()

        def post():
            return client.post(
                "/api/arena/e/map/analyze", headers=headers, content=picture()
            )

        result = post().json()
        assert post().status_code == 401
        client.cookies.set("mushoko_sessao", "qa")
        msg = event(
            "MAP_CONFIG_UPDATE",
            data=dict(
                map_id=result["map_id"],
                grid=dict(
                    cell_size_px=64,
                    meters_per_cell=1,
                    crop_box=result["suggested_crop_box"],
                ),
            ),
        )
        assert client.put(base + "apply", json=msg).status_code == 200
        assert Image.open(BytesIO(client.get(base + "render").content)).size == (
            576,
            576,
        )


def test_concurrency_undo():
    from ..combat import initial
    from ..ws_hub import Hub, Peer

    store = Memory()
    store.write("e", None, initial(state()))
    hub = Hub(store, lambda req, c: (1, "mestre"), None, "hidden")

    def advance(i):
        msg = event("TURN_NEXT")
        msg["payload"]["event_id"] = str(i)
        try:
            return hub.apply("e", Peer(None), Wire.validate_python(msg))[0]
        except RuntimeError:
            return "stale"

    with ThreadPoolExecutor(2) as workers:
        assert sorted(workers.map(advance, [1, 2])) == ["broadcast", "stale"]
    for rev in range(1, 23):
        hub.apply("e", Peer(None), Wire.validate_python(event("TURN_NEXT", rev)))
    assert len(store.row["undo"]) == 20


def test_native():
    import importlib.util
    from ..combat import Rust, perspective

    lib = Path("src/arena/engine_rust/target/debug/libarena_engine.so")
    if not lib.exists():
        pytest.skip("PyO3 missing")
    spec = importlib.util.spec_from_file_location("arena_engine", lib)
    engine = Rust(importlib.util.module_from_spec(spec))
    s = state()
    s.tokens = s.tokens[:1]
    t = s.tokens[0]
    t.vision_m = 5
    t.movement_m = 3
    view, mask = perspective(s, "2", None, "hidden", engine)
    assert mask and view.tokens
    move = Move(token_id="hero", waypoints=[Point(x=104, y=40)])
    mutate(s, "TOKEN_MOVE", move, engine)
    assert t.spent_m == 1
    with pytest.raises(ValueError):
        mutate(
            s,
            "TOKEN_MOVE",
            Move(token_id="hero", waypoints=[Point(x=600, y=40)]),
            engine,
        )


def test_view_history_replay():
    from ..combat import initial

    store = Memory()
    store.write("e", None, initial(state()))
    app = FastAPI()

    def auth(req, c):
        uid = req.cookies.get("user")
        if uid not in ("1", "2"):
            raise PermissionError
        return int(uid), "mestre" if uid == "1" else "jogador"

    app.include_router(router(store, auth, None, "http://testserver"))
    with TestClient(app) as client:

        def ws(uid):
            return client.websocket_connect(
                "/app/arena/ws/e",
                headers={"cookie": "user=" + uid, "origin": "http://testserver"},
            )

        with ws("1") as m:
            m.receive_json()
            request = event(
                "DICE_REQUEST", data=dict(count=2, faces=20, secret_gm=True)
            )
            m.send_json(request)
            result = m.receive_json()
            m.send_json(request)
            assert m.receive_json() == result
            m.send_json(event("VIEW_AS", data={"token_id": "hero"}))
            packet = m.receive_json()
            assert "classified" not in str(packet) and "secret" not in str(packet)
            m.send_json(event("TURN_NEXT"))
            assert m.receive_json()["payload"]["data"]["code"] == "FORBIDDEN"
        for uid, length in [("1", 1), ("2", 0)]:
            assert (
                len(
                    client.get(
                        "/app/arena/encounters/e/history",
                        headers={"cookie": "user=" + uid},
                    ).json()
                )
                == length
            )


def test_move_access():
    from ..combat import initial
    from ..ws_hub import Hub, Peer

    store = Memory()
    store.write("e", None, initial(state()))
    hub = Hub(store, lambda req, c: (2, "jogador"), None, "hidden")
    with pytest.raises(PermissionError):
        hub.apply(
            "e",
            Peer(None),
            Wire.validate_python(
                event(
                    "TOKEN_MOVE",
                    data={"token_id": "secret", "waypoints": [dict(x=5, y=5)]},
                )
            ),
        )
