use super::*;
use crate::path::{cut, touches};
use std::collections::BTreeSet;

fn clear(a: P, b: P, walls: &[&Wall]) -> bool {
    !walls.iter().any(|w| touches(a, b, w.a, w.b, 0.))
}
// A fan of convex wedges; sample both sides of every wall endpoint.
fn fan(o: P, r: f64, inner: f64, walls: &[&Wall], grid: &Grid) -> Vec<Poly> {
    if r <= inner {
        return vec![];
    }
    let tau = std::f64::consts::TAU;
    let mut angles: Vec<_> = (0..96).map(|i| i as f64 * tau / 96.).collect();
    for w in walls {
        for p in [w.a, w.b] {
            let v = p.sub(o);
            let a = v.y.atan2(v.x);
            for d in [-1e-7, 0., 1e-7] {
                angles.push((a + d).rem_euclid(tau))
            }
        }
    }
    angles.sort_by(f64::total_cmp);
    angles.dedup();
    angles.push(tau);
    let mut rays = vec![];
    for a in angles {
        let dir = P {
            x: a.cos(),
            y: a.sin(),
        };
        let end = o.step(dir, r);
        let mut reach = r;
        for w in walls {
            if let Some(t) = cut(o, end, w.a, w.b) {
                reach = reach.min(t * r)
            }
        }
        let (l, t, right, bottom) = grid
            .crop_box
            .as_ref()
            .map_or((0., 0., f64::INFINITY, f64::INFINITY), |b| {
                (b.left, b.top, b.right, b.bottom)
            });
        for (pos, delta, lo, hi) in [(o.x, dir.x, l, right), (o.y, dir.y, t, bottom)] {
            if delta > 0. {
                reach = reach.min((hi - pos) / delta)
            } else if delta < 0. {
                reach = reach.min((lo - pos) / delta)
            }
        }
        rays.push((
            o.step(dir, reach.max(0.)),
            o.step(dir, inner.min(reach).max(0.)),
        ));
    }
    rays.windows(2)
        .map(|v| {
            if inner == 0. {
                vec![o, v[0].0, v[1].0]
            } else {
                vec![v[0].1, v[0].0, v[1].0, v[1].1]
            }
        })
        .filter(|p| area2(p) > EPS)
        .collect()
}
fn area2(p: &[P]) -> f64 {
    edges(p).map(|(a, b)| a.cross(b)).sum()
}
fn clip(mut p: Poly, mask: &[P]) -> Poly {
    for (a, b) in edges(mask) {
        let v = b.sub(a);
        let mut out = vec![];
        for (c, d) in edges(&p) {
            let x = v.cross(c.sub(a));
            let x = if x.abs() < EPS { 0. } else { x };
            let y = v.cross(d.sub(a));
            let y = if y.abs() < EPS { 0. } else { y };
            if x >= 0. {
                out.push(c)
            }
            if (x >= 0.) != (y >= 0.) {
                out.push(c.step(d.sub(c), x / (x - y)))
            }
        }
        p = out;
        if p.len() < 3 {
            break;
        }
    }
    p
}
fn intersect(field: &[Poly], light: Vec<Poly>, out: &mut Vec<Poly>) {
    for wedge in light {
        for mask in field {
            let p = clip(wedge.clone(), mask);
            if area2(&p) > EPS {
                out.push(p)
            }
        }
    }
}
pub(super) fn view(s: State, ids: Value) -> Option<Value> {
    let ids = if ids.is_string() {
        vec![ids]
    } else {
        ids.as_array()?.clone()
    };
    if ids.is_empty() {
        return None;
    }
    let grid = &s.map.grid;
    let k = grid.scale()?;
    let vision: Vec<_> = s
        .walls
        .iter()
        .filter(|w| w.door != "open" && w.blocks_vision)
        .collect();
    let shadows: Vec<_> = s
        .walls
        .iter()
        .filter(|w| w.door != "open" && w.blocks_light)
        .collect();
    let mut lights = vec![];
    for l in &s.lights {
        let center = match (&l.center, &l.token_id) {
            (Some(p), None) => *p,
            (None, Some(id)) => {
                let anchor = s.token(id)?;
                if anchor.layer == "gm_only" {
                    continue;
                }
                anchor.center
            }
            _ => return None,
        };
        if !(l.dim_m / k).is_finite()
            || l.dim_m < l.bright_m
            || l.bright_m < 0.
            || !grid.inside(center, 0.)
        {
            return None;
        }
        lights.push((center, l.bright_m / k, l.dim_m / k));
    }
    let mut visible = vec![];
    let mut dim = vec![];
    let mut seen = BTreeSet::new();
    let ambient = s.map.ambient;
    for id in ids {
        let t = s.token(id.as_str()?)?;
        if t.layer == "gm_only" {
            return None;
        }
        let o = t.center;
        let range = t.vision_m / k;
        if !grid.inside(o, 0.) || !range.is_finite() || range < 0. {
            return None;
        }
        let field = fan(o, range, 0., &vision, grid);
        for token in &s.tokens {
            let p = token.center;
            if token.layer == "gm_only" || !grid.inside(p, 0.) {
                continue;
            }
            if token.id == t.id
                || (p.sub(o).len() <= range + EPS
                    && clear(o, p, &vision)
                    && (ambient > 0.
                        || lights
                            .iter()
                            .any(|&(c, _, r)| p.sub(c).len() <= r + EPS && clear(c, p, &shadows))))
            {
                seen.insert(&token.id);
            }
        }
        if ambient < 1. {
            for &(c, b, r) in &lights {
                intersect(&field, fan(c, b, 0., &shadows, grid), &mut visible);
                if ambient == 0. {
                    intersect(&field, fan(c, r, b, &shadows, grid), &mut dim);
                }
            }
        }
        if ambient >= 1. {
            visible.extend(field)
        } else if ambient > 0. {
            dim.extend(field)
        }
    }
    // Floating point intersections at the crop edge may undershoot by one ulp.
    let (left, top, right, bottom) = grid
        .crop_box
        .as_ref()
        .map_or((0., 0., f64::INFINITY, f64::INFINITY), |b| {
            (b.left, b.top, b.right, b.bottom)
        });
    for p in visible.iter_mut().chain(&mut dim).flatten() {
        p.x = p.x.max(left).min(right);
        p.y = p.y.max(top).min(bottom);
    }
    // Retain the portion of existing memory that still belongs to this crop.
    let mut explored = vec![];
    let mut known = std::collections::HashSet::new();
    let mut remember = |poly: Poly| {
        // JSON round trips and native/WASM trigonometry can differ by a few ulps.
        // Quantize the lookup key only, never the geometry sent to clients.
        let key: Vec<_> = poly
            .iter()
            .map(|p| ((p.x * 1e8).round().to_bits(), (p.y * 1e8).round().to_bits()))
            .collect();
        if known.insert(key) {
            explored.push(poly)
        }
    };
    for mut poly in s.explored {
        if poly.len() < 3 {
            return None;
        }
        if grid.crop_box.is_some() && poly.iter().any(|p| !grid.inside(*p, 0.)) {
            poly = clip(
                poly,
                &[
                    P { x: left, y: top },
                    P { x: right, y: top },
                    P {
                        x: right,
                        y: bottom,
                    },
                    P { x: left, y: bottom },
                ],
            );
            if area2(&poly).abs() <= EPS {
                continue;
            }
            for p in &mut poly {
                p.x = p.x.max(left).min(right);
                p.y = p.y.max(top).min(bottom);
            }
        }
        remember(poly);
    }
    for p in visible.iter().chain(&dim) {
        remember(p.clone())
    }
    Some(json!({"visible":visible,"dim":dim,"explored":explored,"token_ids":seen}))
}
