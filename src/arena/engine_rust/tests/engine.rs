use arena_engine::*;
use serde_json::{Value, json};
fn scene() -> Value {
    json!({"map":{"grid":{"cell_size_px":10,"meters_per_cell":1}},"tokens":[
{"id":"a","center":{"x":10,"y":10},"vision_m":10,"movement_m":4,"dash_m":8},
{"id":"b","center":{"x":50,"y":10}}]})
}
fn call(f: fn(&str, &str) -> String, s: &Value, arg: Value) -> Value {
    serde_json::from_str(&f(&s.to_string(), &arg.to_string())).unwrap()
}
fn walk(s: &Value) -> Value {
    call(
        movement,
        s,
        json!({"token_id":"a","waypoints":[{"x":50,"y":10}]}),
    )
}
fn wall() -> Value {
    json!({"a":{"x":30,"y":5},"b":{"x":30,"y":15},"door":"closed"})
}
#[test]
fn snap_offsets() {
    for kind in ["square", "hex"] {
        let g =
            json!({"kind":kind,"cell_size_px":10,"meters_per_cell":1,"offset_x":-2,"offset_y":3});
        assert_eq!(call(snap, &g, json!({"x":3,"y":3}))["q"], 0);
        if kind == "hex" {
            assert_eq!(call(snap, &g, json!({"x":3,"y":12}))["r"], 1);
        }
    }
}
#[test]
fn collision() {
    let mut s = scene();
    s["walls"] = json!([wall()]);
    assert_eq!(walk(&s)["status"], "Blocked");
    s["walls"][0]["door"] = json!("open");
    assert_eq!(walk(&s)["status"], "Normal");
    for y in [10, 15] {
        s["walls"] = json!([{"a":{"x":20,"y":y},"b":{"x":30,"y":y}}]);
        assert_eq!(walk(&s)["allowed"], false);
    }
    s["walls"] = json!([{"a":{"x":55,"y":10},"b":{"x":60,"y":10}}]);
    assert_eq!(walk(&s)["allowed"], false);
}
#[test]
fn terrain() {
    let mut s = scene();
    let zone = |x, y, m| json!({"polygon":[{"x":x,"y":0},{"x":y,"y":0},{"x":y,"y":20},{"x":x,"y":20}],"multiplier":m});
    s["terrain"] = json!([zone(12, 18, 2), zone(15, 19, 3), zone(40, 45, 2)]);
    let r = walk(&s);
    assert!((r["cost_m"].as_f64().unwrap() - 5.6).abs() < 1e-7);
    assert_eq!(r["status"], "Dash");
    assert_eq!(r["allowed"], false);
    s["tokens"][0]["spent_m"] = json!(3);
    assert_eq!(walk(&s)["status"], "OutOfRange");
}
#[test]
fn waypoints() {
    let mut s = scene();
    let m = json!({"token_id":"a","waypoints":[{"x":10,"y":30},{"x":50,"y":30}],"dash":true});
    assert_eq!(call(movement, &s, m)["remaining_m"], 2.0);
    s["tokens"][0]["movement_m"] = Value::Null;
    assert_eq!(walk(&s)["allowed"], false);
    s["tokens"][0]["size"] = json!(3);
    assert_eq!(walk(&s)["status"], "Blocked");
}
#[test]
fn templates() {
    for shape in ["circle", "line", "square", "cone"] {
        let t = json!({"shape":shape,"origin":{"x":10,"y":10},"direction_deg":0,"range_m":if shape=="square"{8}else{4},"angle_deg":60,"width_m":2});
        assert_eq!(call(aoe, &scene(), t)["token_ids"], json!(["a", "b"]));
    }
}
#[test]
fn sight() {
    let mut s = scene();
    let see = |s: &Value| call(visibility, s, json!("a"));
    s["walls"] = json!([wall()]);
    assert_eq!(see(&s)["token_ids"], json!(["a"]));
    s["walls"][0]["blocks_vision"] = json!(false);
    assert_eq!(see(&s)["token_ids"], json!(["a", "b"]));
    s["map"]["ambient"] = json!(0);
    s["lights"] = json!([{"token_id":"a","bright_m":1,"dim_m":5}]);
    assert_eq!(see(&s)["token_ids"], json!(["a"]));
    s["walls"][0]["door"] = json!("open");
    let v = see(&s);
    assert_eq!(v["token_ids"], json!(["a", "b"]));
    assert!(!v["dim"].as_array().unwrap().is_empty());
    s["explored"] = v["explored"].clone();
    s["lights"] = json!([]);
    let dark = see(&s);
    assert_eq!(dark["token_ids"], json!(["a"]));
    assert_eq!(dark["explored"], s["explored"]);
}
#[test]
fn invalid() {
    assert_eq!(movement("{}", "{}"), r#"{"error":"INVALID"}"#);
}

#[test]
fn crop_and_scaled_base() {
    let mut s = scene();
    s["map"]["grid"]["crop_box"] = json!({"left":0,"top":0,"right":56,"bottom":20});
    assert_eq!(walk(&s)["allowed"], true);
    s["tokens"][0]["size"] = json!(2);
    assert_eq!(walk(&s)["status"], "Blocked");
}
#[test]
fn fixed_light_and_shared_view() {
    let mut s = scene();
    s["map"]["ambient"] = json!(0);
    s["lights"] = json!([{"center":{"x":51,"y":10},"bright_m":1,"dim_m":2}]);
    s["tokens"][1]["vision_m"] = json!(1);
    let see = |s: &Value, arg| call(visibility, s, arg);
    assert_eq!(see(&s, json!("a"))["token_ids"], json!(["a", "b"]));
    s["walls"] = json!([wall()]);
    assert_eq!(see(&s, json!("a"))["token_ids"], json!(["a"]));
    assert_eq!(see(&s, json!(["a", "b"]))["token_ids"], json!(["a", "b"]));
}
#[test]
fn polygons_are_valid_points() {
    let s = scene();
    let v = call(visibility, &s, json!("a"));
    for poly in v["visible"].as_array().unwrap() {
        for p in poly.as_array().unwrap() {
            for key in ["x", "y"] {
                assert!(p[key].as_f64().unwrap() >= 0., "{p}");
            }
        }
    }
}
#[test]
fn cone_origin_and_outside() {
    let t = json!({"origin":{"x":10,"y":10},"shape":"cone","range_m":10,"direction_deg":180,"angle_deg":30});
    assert_eq!(call(aoe, &scene(), t)["token_ids"], json!(["a"]));
}

#[test]
fn private_anchor_cannot_light_player_view() {
    let mut s = scene();
    s["map"]["ambient"] = json!(0);
    s["tokens"]
        .as_array_mut()
        .unwrap()
        .push(json!({"id":"private","layer":"gm_only","center":{"x":50,"y":10},"vision_m":10}));
    let before = call(visibility, &s, json!("a"));
    s["lights"] = json!([{"token_id":"private","bright_m":1,"dim_m":2}]);
    let after = call(visibility, &s, json!("a"));
    assert_eq!(before["token_ids"], after["token_ids"]);
    assert!(after == before);
    assert_eq!(
        call(visibility, &s, json!("private")),
        json!({"error":"INVALID"})
    );
}
