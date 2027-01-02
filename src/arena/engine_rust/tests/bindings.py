"""Compare the two built modules on identical v1 inputs."""

import importlib.util
import json
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "arena_engine", root / "target/debug/libarena_engine.so"
)
engine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)
state = json.loads((root / "../schemas/examples.json").read_text())["valid"][0][
    "payload"
]["data"]
state["tokens"][0].update(vision_m=5, movement_m=3)
args = [
    ("snap", state["map"]["grid"], {"x": 64, "y": 64}, "q", 1),
    (
        "movement",
        state,
        {"token_id": "hero", "waypoints": [{"x": 96, "y": 32}]},
        "allowed",
        True,
    ),
    ("visibility", state, "hero", "token_ids", ["hero"]),
    (
        "aoe",
        state,
        {
            "origin": {"x": 32, "y": 32},
            "direction_deg": 0,
            "shape": "circle",
            "range_m": 2,
        },
        "token_ids",
        ["hero"],
    ),
    ("movement", {}, {}, "error", "INVALID"),
]
js = """
const engine=require('./target/node/arena_engine.js')
const inputs=JSON.parse(require('fs').readFileSync(0,'utf8'))
console.log(JSON.stringify(inputs.map(([fn,a,b])=>JSON.parse(engine[fn](JSON.stringify(a),JSON.stringify(b))))))
"""
output = json.loads(
    subprocess.check_output(
        ["node", "-e", js], cwd=root, input=json.dumps(args).encode()
    )
)
for (name, a, b, key, expected), wasm in zip(args, output, strict=True):
    native = json.loads(getattr(engine, name)(json.dumps(a), json.dumps(b)))
    assert native[key] == wasm[key] == expected
    assert native.keys() == wasm.keys()
    print(name, key, expected)


# Exercise both bindings with the same persisted JSON, including switching runtime.
def compare(state, ids):
    py = json.loads(engine.visibility(json.dumps(state), json.dumps(ids)))
    batch = [["visibility", state, ids]]
    (wasm,) = json.loads(
        subprocess.check_output(
            ["node", "-e", js], cwd=root, input=json.dumps(batch).encode()
        )
    )
    assert py["token_ids"] == wasm["token_ids"]
    box = state["map"]["grid"]["crop_box"]
    for key in ("visible", "dim", "explored"):
        for left, right in zip(py[key], wasm[key], strict=True):
            assert len(left) >= 3
            for a, b in zip(left, right, strict=True):
                for p in (a, b):
                    assert (
                        box["left"] <= p["x"] <= box["right"]
                        and box["top"] <= p["y"] <= box["bottom"]
                    ), p
                assert max(abs(a[k] - b[k]) for k in ("x", "y")) < 1e-8, (a, b)
    return py


def exploration(box):
    def token(name, x):
        return dict(id=name, name=name, center=dict(x=x, y=80), vision_m=4)

    scene = dict(
        campaign_id="test",
        layers=[],
        tokens=[token("a", 45), token("b", 275), token("old", 50)],
        map=dict(
            map_id="m", grid=dict(cell_size_px=20, meters_per_cell=1, crop_box=box)
        ),
    )
    a, b = [compare(scene, i) for i in ("a", "b")]
    both = compare(scene, ["a", "b"])
    assert a["token_ids"] == ["a", "old"] and b["token_ids"] == ["b"]
    assert both["token_ids"] == ["a", "b", "old"]
    assert both["explored"] == a["explored"] + b["explored"]
    for ids, prior in [("a", a), (["a", "b"], both)]:
        scene["explored"] = prior["explored"]
        replay = compare(scene, ids)
        assert len(replay["explored"]) == len(prior["explored"]), (
            "duplicate after reload"
        )
    scene["explored"] = a["explored"]
    scene["tokens"][0] = token("a", 160)
    scene["map"]["ambient"] = 0.5
    moved = compare(scene, "a")
    assert moved["token_ids"] == ["a"] and moved["dim"]
    assert len(moved["explored"]) > len(a["explored"])
    assert all(p["x"] < 250 for poly in moved["explored"] for p in poly)
    scene["map"]["ambient"] = 0
    scene["explored"] = moved["explored"]
    dark = compare(scene, "a")
    assert dark["token_ids"] == ["a"] and not dark["visible"] and not dark["dim"]
    assert len(dark["explored"]) == len(moved["explored"])
    print(
        "box",
        box,
        "individual/combined/moved",
        *[len(v["explored"]) for v in (a, both, moved)],
    )
    return scene


full = exploration(dict(left=0, top=0, right=320, bottom=160))
crop = exploration(dict(left=30, top=20, right=290, bottom=140))
crop["explored"] = full["explored"]
assert compare(crop, "a")["explored"]

# Boundary fixtures are explicit inputs. Only Rust defines the tolerance policy.
moves = []
for dash, spent in [(False, 1), (True, 5)]:
    for extra, ok in [(0, True), (0.0000000005, True), (0.000000002, False)]:
        hero = dict(
            id="a",
            name="A",
            center=dict(x=10, y=10),
            movement_m=4,
            dash_m=8,
            spent_m=spent + extra,
        )
        scene = dict(
            map=dict(grid=dict(cell_size_px=10, meters_per_cell=1)), tokens=[hero]
        )
        move = dict(token_id="a", waypoints=[dict(x=40, y=10)], dash=dash)
        moves.append(("movement", scene, move, ok))
    hero = dict(hero, spent_m=0)
    scene = dict(scene, tokens=[hero])
    for change in [
        dict(walls=[dict(a=dict(x=20, y=0), b=dict(x=20, y=20))]),
        dict(tokens=[dict(hero, movement_m=None, dash_m=None)]),
    ]:
        moves.append(("movement", dict(scene, **change), move, False))
outputs = json.loads(
    subprocess.check_output(
        ["node", "-e", js], cwd=root, input=json.dumps(moves).encode()
    )
)
for (_, s, m, ok), out in zip(moves, outputs, strict=True):
    py = json.loads(engine.movement(json.dumps(s), json.dumps(m)))
    assert out == py and py["allowed"] is ok
    assert py["remaining_m"] is None or py["remaining_m"] >= 0
print("movement parity", len(outputs))


def private_lights():
    tokens = [
        dict(id=i, name=i, center=dict(x=x, y=80), vision_m=6)
        for i, x in [("a", 60), ("b", 240), ("enemy", 110), ("secret", 110)]
    ]
    tokens[-1]["layer"] = "gm_only"
    scene = dict(
        tokens=tokens,
        map=dict(
            ambient=0,
            grid=dict(
                cell_size_px=20,
                meters_per_cell=1,
                crop_box=dict(left=0, top=0, right=320, bottom=160),
            ),
        ),
    )
    light = dict(token_id="secret", bright_m=1, dim_m=2)
    for ids in ["a", ["a", "b"]]:
        baseline = compare(scene, ids)
        assert "enemy" not in baseline["token_ids"]
        for x, r in [(110, 2), (110, 0), (230, 2), (500, 2)]:
            tokens[-1]["center"]["x"] = x
            private = dict(light, bright_m=r / 2, dim_m=r)
            assert compare(dict(scene, lights=[private]), ids) == baseline
        tokens[-1]["center"]["x"] = 110
        public = dict(light, token_id="a", bright_m=2, dim_m=3)
        lit = compare(dict(scene, lights=[public]), ids)
        assert "enemy" in lit["token_ids"] and lit["visible"] and lit["dim"]
        assert compare(dict(scene, lights=[public, light]), ids) == lit
    print("private light isolation: individual and combined")


private_lights()
