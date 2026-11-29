"""Conservative, evidence-backed modeling suggestions for SolidCraft 0.50."""
import math


def _equal(a, b):
    return math.isclose(a, b, rel_tol=0.0, abs_tol=1e-6)


def _candidate(feature, sketch_by_id):
    summary, detail = feature["summary"], feature["detail"]
    if not detail or any(summary.get(k) or detail.get(k) for k in ("suppressed", "rolled_back", "error", "warning")):
        return None
    d = detail.get("definition", {})
    if detail.get("type") != "extrude" or d.get("operation") != "cut":
        return None
    if d.get("extent", {}).get("through_all") is not True or d.get("profiles") != {"type": "all"}:
        return None
    if not isinstance(d.get("targets"), list) or len(d["targets"]) != 1 or d["targets"][0] == "*":
        return None
    sketch = sketch_by_id.get(d.get("sketch"))
    if not sketch or not sketch["detail"]:
        return None
    s = sketch["detail"]
    if s.get("status") != "solved" or s.get("links") != []:
        return None
    if s.get("wires") != []:
        return None
    curves = [x for x in s.get("curves", []) if not x.get("construction")]
    if len(curves) != 1 or curves[0].get("type") != "circle" or curves[0].get("link"):
        return None
    circle = curves[0]
    center, radius, plane = circle.get("center_at"), circle.get("radius"), s.get("world_plane")
    if not isinstance(center, list) or len(center) != 2 or not isinstance(radius, (int, float)) or radius <= 0 or not plane:
        return None
    if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in [*center, radius]):
        return None
    signature = {k: v for k, v in d.items() if k != "sketch"}
    return (feature, sketch, signature, plane, center, radius)


def repeated_cut_hints(snapshot):
    """Recognize a simple equally spaced row, without guessing missing details.

    Require a consecutive run of sketch/cut pairs and identical world planes.
    This intentionally does not handle arbitrary 2-D grids or transformed planes.
    """
    features = snapshot["features"]
    sketches = {s["summary"]["id"]: s for s in snapshot["sketches"]}
    runs, current = [], []
    for i, feature in enumerate(features):
        candidate = _candidate(feature, sketches)
        if candidate is None:
            continue
        sketch_id = candidate[1]["summary"]["id"]
        if i == 0 or features[i - 1]["summary"]["id"] != sketch_id:
            continue
        if current and (i != current[-1][0] + 2 or
                        candidate[2] != current[-1][1][2] or
                        candidate[3] != current[-1][1][3] or
                        not _equal(candidate[5], current[-1][1][5])):
            runs.append(current)
            current = []
        current.append((i, candidate))
    if current:
        runs.append(current)

    result = []
    for run in runs:
        if len(run) < 3:
            continue
        candidates = [x[1] for x in run]
        # Fit a line using the most distant pair, then sort by projection.
        centers = [x[4] for x in candidates]
        a, b = max(((a, b) for a in centers for b in centers), key=lambda ab: math.dist(*ab))
        length = math.dist(a, b)
        if length <= 1e-6:
            continue
        axis = [(b[k] - a[k]) / length for k in range(2)]
        if axis[0] < -1e-6 or (_equal(axis[0], 0) and axis[1] < 0):
            a = b
            axis = [-x for x in axis]
        projected = []
        for center in centers:
            v = [center[k] - a[k] for k in range(2)]
            t = sum(v[k] * axis[k] for k in range(2))
            if math.hypot(*(v[k] - t * axis[k] for k in range(2))) > 1e-6:
                break
            projected.append(t)
        if len(projected) != len(centers):
            continue
        projected.sort()
        spacing = projected[1] - projected[0]
        if spacing <= 2 * candidates[0][5] or not all(_equal(y - x, spacing) for x, y in zip(projected, projected[1:])):
            continue
        ids = [x[0]["summary"]["id"] for x in candidates]
        evidence = sorted({i for x in candidates for item in x[:2] for i in item["evidence"]})
        result.append({
            "rule": "feature.repeated_circle_cuts", "severity": "suggestion",
            "entity": {"kind": "feature_group", "id": ids, "name": "Repeated through cuts"},
            "message": f"{len(ids)} separate equal-radius through cuts at {spacing:.6g} mm spacing; investigate a native rectangular feature pattern or sketch pattern. Verify geometry and design intent before replacing.",
            "confidence": "candidate", "evidence": evidence,
            "facts": {"feature_ids": ids, "sketch_ids": [x[1]["summary"]["id"] for x in candidates],
                      "count": len(ids), "diameter_mm": 2 * candidates[0][5],
                      "spacing_mm": spacing, "direction_sketch": axis, "centers_sketch_mm": centers}
        })
    return result
