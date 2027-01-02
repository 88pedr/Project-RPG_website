//! Arena v1. Both adapters take JSON strings after transport validation.
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
mod path;
mod sight;
const EPS: f64 = 1e-9;
type Poly = Vec<P>;
#[derive(Clone, Copy, Deserialize, Serialize, PartialEq)]
struct P {
    x: f64,
    y: f64,
}
impl P {
    fn sub(self, b: P) -> P {
        P {
            x: self.x - b.x,
            y: self.y - b.y,
        }
    }
    fn step(self, v: P, t: f64) -> P {
        P {
            x: self.x + t * v.x,
            y: self.y + t * v.y,
        }
    }
    fn cross(self, b: P) -> f64 {
        self.x * b.y - self.y * b.x
    }
    fn dot(self, b: P) -> f64 {
        self.x * b.x + self.y * b.y
    }
    fn len(self) -> f64 {
        self.x.hypot(self.y)
    }
    fn valid(self) -> bool {
        self.x >= 0. && self.y >= 0.
    }
}
#[derive(Deserialize)]
struct Bounds {
    left: f64,
    right: f64,
    top: f64,
    bottom: f64,
}
#[derive(Deserialize, Default)]
#[serde(rename_all = "lowercase")]
enum Kind {
    #[default]
    Square,
    Hex,
}
#[derive(Deserialize)]
struct Grid {
    cell_size_px: f64,
    meters_per_cell: f64,
    #[serde(default)]
    kind: Kind,
    #[serde(default)]
    offset_x: f64,
    #[serde(default)]
    offset_y: f64,
    crop_box: Option<Bounds>,
}
impl Grid {
    fn scale(&self) -> Option<f64> {
        let k = self.meters_per_cell / self.cell_size_px;
        (self.cell_size_px > 0. && k.is_finite() && k > 0.).then_some(k)
    }
    fn inside(&self, p: P, r: f64) -> bool {
        self.crop_box.as_ref().map_or(p.x >= r && p.y >= r, |b| {
            p.x - r >= b.left && p.y - r >= b.top && p.x + r <= b.right && p.y + r <= b.bottom
        })
    }
}
fn one() -> f64 {
    1.
}
fn yes() -> bool {
    true
}
#[derive(Deserialize)]
struct Map {
    grid: Grid,
    #[serde(default = "one")]
    ambient: f64,
}
#[derive(Deserialize)]
struct Token {
    id: String,
    center: P,
    #[serde(default = "one")]
    size: f64,
    #[serde(default)]
    vision_m: f64,
    movement_m: Option<f64>,
    dash_m: Option<f64>,
    #[serde(default)]
    spent_m: f64,
    #[serde(default)]
    layer: String,
}
#[derive(Deserialize)]
struct Wall {
    a: P,
    b: P,
    #[serde(default)]
    door: String,
    #[serde(default = "yes")]
    blocks_movement: bool,
    #[serde(default = "yes")]
    blocks_light: bool,
    #[serde(default = "yes")]
    blocks_vision: bool,
}
#[derive(Deserialize)]
struct Zone {
    polygon: Poly,
    multiplier: f64,
}
#[derive(Deserialize)]
struct Light {
    center: Option<P>,
    token_id: Option<String>,
    bright_m: f64,
    dim_m: f64,
}
#[derive(Deserialize)]
struct State {
    map: Map,
    tokens: Vec<Token>,
    #[serde(default)]
    walls: Vec<Wall>,
    #[serde(default)]
    terrain: Vec<Zone>,
    #[serde(default)]
    lights: Vec<Light>,
    #[serde(default)]
    explored: Vec<Poly>,
}
impl State {
    fn token(&self, id: &str) -> Option<&Token> {
        self.tokens.iter().find(|t| t.id == id)
    }
}
fn edges(p: &[P]) -> impl Iterator<Item = (P, P)> + '_ {
    p.iter().copied().zip(p.iter().copied().cycle().skip(1))
}
fn nearest(g: Grid, p: P) -> Option<Value> {
    g.scale()?;
    if !p.valid() {
        return None;
    }
    let s = g.cell_size_px;
    let (dx, dy) = match g.kind {
        Kind::Square => (0., 1.),
        Kind::Hex => (0.5, 3f64.sqrt() / 2.),
    };
    let y = (p.y - g.offset_y) / s / dy;
    let x = (p.x - g.offset_x) / s - dx * y;
    if !x.is_finite() || !y.is_finite() || x.abs().max(y.abs()) > 9007199254740990. {
        return None;
    }
    let mut best = f64::INFINITY;
    let mut result = None;
    for q in x.floor() as i64..=x.ceil() as i64 {
        for r in y.floor() as i64..=y.ceil() as i64 {
            let center = P {
                x: g.offset_x + s * (q as f64 + dx * r as f64),
                y: g.offset_y + s * dy * r as f64,
            };
            let d = center.sub(p).len();
            if d < best - EPS {
                best = d;
                result = Some(json!({ "q":q,"r":r,"center":center}));
            }
        }
    }
    result
}
#[derive(Deserialize)]
struct Template {
    shape: String,
    origin: P,
    direction_deg: f64,
    range_m: f64,
    width_m: Option<f64>,
    angle_deg: Option<f64>,
}
fn area(s: State, t: Template) -> Option<Value> {
    let k = s.map.grid.scale()?;
    let a = t.direction_deg.to_radians();
    let u = P {
        x: a.cos(),
        y: a.sin(),
    };
    if !t.origin.valid() || t.range_m <= 0. || !(0.0..360.).contains(&t.direction_deg) {
        return None;
    }
    let r = t.range_m + EPS;
    let mut ids = vec![];
    if !matches!(t.shape.as_str(), "circle" | "square" | "line" | "cone")
        || t.shape == "line" && t.width_m? <= 0.
        || t.shape == "cone" && !(0. < t.angle_deg? && t.angle_deg? <= 360.)
    {
        return None;
    }
    for token in s.tokens {
        let v = token.center.sub(t.origin);
        let x = v.dot(u) * k;
        let y = v.cross(u).abs() * k;
        let hit = match t.shape.as_str() {
            "circle" => v.len() * k <= r,
            "square" => 2. * x.abs().max(y) <= r,
            "line" => x >= -EPS && x <= r && 2. * y <= t.width_m? + EPS,
            "cone" => {
                v.len() * k <= EPS
                    || (v.len() * k <= r && y.atan2(x) <= t.angle_deg?.to_radians() / 2. + EPS)
            }
            _ => return None,
        };
        if hit && token.layer != "gm_only" {
            ids.push(token.id)
        }
    }
    ids.sort();
    Some(json!({"token_ids":ids}))
}
macro_rules! binding {
    ($name:ident, $func:path) => {
        #[cfg_attr(feature = "wasm", wasm_bindgen::prelude::wasm_bindgen)]
        #[cfg_attr(feature = "python", pyo3::pyfunction)]
        pub fn $name(first: &str, second: &str) -> String {
            let run = || {
                let a = serde_json::from_str(first).ok()?;
                let b = serde_json::from_str(second).ok()?;
                $func(a, b)
            };
            run().unwrap_or_else(|| json!({"error":"INVALID"})).to_string()
        }
    };
}
binding!(snap, nearest);
binding!(aoe, area);
binding!(movement, path::measure);
binding!(visibility, sight::view);
#[cfg(feature = "python")]
#[pyo3::pymodule]
fn arena_engine(m: &pyo3::Bound<'_, pyo3::types::PyModule>) -> pyo3::PyResult<()> {
    use pyo3::prelude::*;
    m.add_function(wrap_pyfunction!(snap, m)?)?;
    m.add_function(wrap_pyfunction!(movement, m)?)?;
    m.add_function(wrap_pyfunction!(aoe, m)?)?;
    m.add_function(wrap_pyfunction!(visibility, m)?)
}
