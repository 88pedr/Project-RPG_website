use super::*;
#[derive(Deserialize)]
pub(super) struct Move {
    token_id: String,
    waypoints: Poly,
    #[serde(default)]
    dash: bool,
}

// Fraction on AB at the intersection with CD, including both endpoints.
pub(super) fn cut(a: P, b: P, c: P, d: P) -> Option<f64> {
    let v = b.sub(a);
    let w = d.sub(c);
    let det = v.cross(w);
    if det == 0. {
        return None;
    }
    let t = c.sub(a).cross(w) / det;
    let u = c.sub(a).cross(v) / det;
    let unit = -EPS..=1. + EPS;
    (unit.contains(&t) && unit.contains(&u)).then(|| t.clamp(0., 1.))
}
fn distance(a: P, b: P, p: P) -> f64 {
    let v = b.sub(a);
    let w = p.sub(a);
    if v.len() == 0. {
        return w.len();
    }
    a.step(v, (w.dot(v) / v.dot(v)).clamp(0., 1.)).sub(p).len()
}
// Swept circular base. Endpoint projections also handle parallel/collinear segments.
pub(super) fn touches(a: P, b: P, c: P, d: P, r: f64) -> bool {
    cut(a, b, c, d).is_some()
        || [
            distance(a, b, c),
            distance(a, b, d),
            distance(c, d, a),
            distance(c, d, b),
        ]
        .iter()
        .any(|x| *x <= r + EPS)
}
fn inside(p: P, polygon: &[P]) -> bool {
    let mut within = false;
    for (a, b) in edges(polygon) {
        if distance(a, b, p) <= EPS {
            return true;
        }
        if (a.y > p.y) != (b.y > p.y) && p.x < a.x + (b.x - a.x) * (p.y - a.y) / (b.y - a.y) {
            within = !within
        }
    }
    within
}
fn weighted(a: P, b: P, zones: &[Zone]) -> f64 {
    let v = b.sub(a);
    let mut cuts = vec![0., 1.];
    for z in zones {
        for (c, d) in edges(&z.polygon) {
            if let Some(t) = cut(a, b, c, d) {
                cuts.push(t)
            } else if v.len() > 0. && distance(a, b, c) <= EPS {
                cuts.push((c.sub(a).dot(v) / v.dot(v)).clamp(0., 1.))
            }
        }
    }
    cuts.sort_by(f64::total_cmp);
    cuts.dedup();
    // Membership is constant only between consecutive boundary crossings.
    cuts.windows(2)
        .map(|pair| {
            let p = a.step(v, (pair[0] + pair[1]) / 2.);
            let factor = zones
                .iter()
                .filter(|z| inside(p, &z.polygon))
                .map(|z| z.multiplier)
                .fold(1., f64::max);
            (pair[1] - pair[0]) * factor
        })
        .sum()
}
pub(super) fn measure(s: State, m: Move) -> Option<Value> {
    let g = &s.map.grid;
    let k = g.scale()?;
    let t = s.token(&m.token_id)?;
    if !(1..=256).contains(&m.waypoints.len())
        || !matches!(t.size, 1. | 2. | 3.)
        || t.spent_m < 0.
        || s.terrain
            .iter()
            .any(|z| z.polygon.len() < 3 || z.multiplier < 1.)
    {
        return None;
    }
    let radius = g.cell_size_px * t.size / 2.;
    let mut a = t.center;
    let mut blocked = !g.inside(a, radius);
    let (mut distance, mut cost) = (0., 0.);
    for b in m.waypoints {
        if !b.valid() {
            return None;
        }
        blocked |= !g.inside(b, radius)
            || s.walls
                .iter()
                .any(|w| w.door != "open" && w.blocks_movement && touches(a, b, w.a, w.b, radius));
        let len = b.sub(a).len() * k;
        distance += len;
        cost += len * weighted(a, b, &s.terrain);
        a = b;
    }
    let total = t.spent_m + cost;
    if !total.is_finite() {
        return None;
    }
    let status = if blocked {
        "Blocked"
    } else if t.movement_m.is_some_and(|x| total <= x + EPS) {
        "Normal"
    } else if t.dash_m.is_some_and(|x| total <= x + EPS) {
        "Dash"
    } else {
        "OutOfRange"
    };
    let budget = if m.dash { t.dash_m } else { t.movement_m };
    let allowed = !blocked && t.movement_m.is_some() && budget.is_some_and(|x| total <= x + EPS);
    Some(
        json!({"status":status,"allowed":allowed,"distance_m":distance,"cost_m":cost,"remaining_m":budget.map(|x|(x-total).max(0.))}),
    )
}
