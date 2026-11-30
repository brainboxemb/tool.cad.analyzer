"""Report measured repetition candidates, without rewriting the native history."""
from collections import defaultdict
import json
from math import isfinite
import re

from .placement_expressions import evaluate


def analyze(snapshot):
    """Return reviewable families, regular runs and parameter evidence."""
    if snapshot.get("schema") != "snapshot/0.1" or snapshot["document"]["units"] != "mm":
        return {"schema": "design-recognition/1", "source_sha256": snapshot["source"].get("sha256"),
                "groups": [], "skipped": [], "note": "Unsupported snapshot schema or units."}
    params = {p["name"]: p for p in snapshot["parameters"]}
    sketches = {e["detail"]["id"]: e["detail"] for e in snapshot["sketches"]
                if e.get("detail") and not any(e["summary"].get(k) or e["detail"].get(k)
                   for k in ("suppressed", "rolled_back", "error"))}
    evidence = {e["summary"]["id"]: e.get("evidence", []) for e in snapshot["features"]}
    sketch_evidence = {e["summary"]["id"]: e.get("evidence", []) for e in snapshot["sketches"]}
    history = [e.get("detail") for e in snapshot["features"]]
    positions = {d["id"]: i for i, d in enumerate(history) if d}
    families = defaultdict(list)
    skipped = []
    for index, (entry, d) in enumerate(zip(snapshot["features"], history)):
        summary = entry["summary"]
        if not d or index >= snapshot["document"]["marker"] or any(
                summary.get(k) or d.get(k) for k in ("suppressed", "rolled_back", "error")):
            continue
        kind = d.get("type_name")
        if kind not in ("ExtrudeFeature", "CylinderFeature", "ConeFeature"):
            continue
        try:
            key, row = _describe(d, sketches, params, positions)
        except (ValueError, KeyError, TypeError, IndexError, OverflowError) as exc:
            skipped.append({"feature_id": d["id"], "reason": str(exc), "evidence": evidence[d["id"]]})
            continue
        row["warning"] = row["warning"] or summary.get("warning")
        row["evidence"] = sorted(set(evidence[d["id"]] + sketch_evidence.get(row["sketch_id"], []) +
                                     [snapshot["coverage"]["parameters_evidence"]]))
        families[key].append(row)

    groups = []
    for rows in families.values():
        if len(rows) < 2:
            continue
        runs = _runs(rows)
        groups.append({
            "kind": rows[0]["kind"],
            "members": rows,
            "regular_runs": runs,
            "shared_value_candidates": _shared_values(rows),
            "review_question": (
                "Which dimensions should be shared, and should repetition keep "
                "pitch, count or edge clearance fixed when the model changes?"
            ),
        })
    return {
        "schema": "design-recognition/1",
        "source_sha256": snapshot["source"]["sha256"],
        "coordinate_rounding_mm": 0.000001,
        "capture_scope": snapshot["coverage"]["scope"],
        "confidence": "candidate",
        "groups": groups,
        "skipped": skipped,
        "note": ("Measured candidate families only; no inferred intent or "
                 "geometry equivalence. Axis-aligned runs only; rotations, "
                 "shape reflection and arbitrary direction patterns are not recognized."),
    }



def summary_lines(result):
    """Compact human/AI-facing interpretation, with IDs for native lookup."""
    lines = ["## Repeated design structures", "",
             "Observed geometric similarities are candidates for shared parameters or patterns, not recovered design intent.", ""]
    if not result["groups"]:
        lines += ["No repeated families recognized in the captured scope.", ""]
    for group in result["groups"]:
        ids = ", ".join(str(m["feature_id"]) for m in group["members"])
        lines.append(f"- {group['kind']}: {len(group['members'])} similar operations (feature IDs: {ids}).")
        for run in group["regular_runs"]:
            lines.append(f"  - {run['count']} placements along {run['axis']} at {run['pitch_mm']:.6g} mm; "
                         "review history and target API before replacing with a pattern.")
        for candidate in group["shared_value_candidates"]:
            lines.append(f"  - Shared-value candidate: {candidate['label']} = {candidate['value']:.6g} "
                         f"{candidate['unit']} ({len(candidate['parameter_ids'])} parameter IDs).")
    lines += ["", f"Skipped eligible operations: {len(result['skipped'])}.",
              result["note"], ""]
    return lines

def _numeric(value):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError("Nonfinite or nonnumeric geometry")
    return round(value, 6)


def _vector(value, length):
    if len(value) != length:
        raise ValueError("Unexpected vector dimension")
    return tuple(_numeric(v) for v in value)


def _profile(sketch):
    """Translation-invariant line/arc signature in the measured sketch frame."""
    curves = {c["id"]: c for c in sketch["curves"]}
    profiles = sketch["profiles"]
    if not profiles or len(curves) != len(sketch["curves"]):
        raise ValueError("Missing or duplicate profile geometry")
    ids = [i for p in profiles for i in p["curves"]]
    if (len(ids) != len(set(ids)) or set(ids) != set(curves)
            or any(p.get("holes") for p in profiles)):
        raise ValueError("Nested, unused or shared curve geometry")
    if any(c.get("construction") or c["type"] not in ("line", "arc")
           for c in curves.values()):
        raise ValueError("Unsupported profile curve")
    endpoints = [p for c in curves.values() for p in (c["start_at"], c["end_at"])]
    for p in endpoints:
        _vector(p, 2)  # Validate without rounding before translation normalization.
    origin = tuple(min(p[i] for p in endpoints) for i in range(2))

    def local(p):
        _vector(p, 2)
        return tuple(_numeric(p[i] - origin[i]) for i in range(2))

    def segment(c):
        a, b = local(c["start_at"]), local(c["end_at"])
        if c["type"] == "line":
            return ("line", *sorted((a, b)))
        # Native arcs use CCW start/end ordering; retain it and the center.
        return ("arc", a, b, local(c["center_at"]), _numeric(c["radius"]))

    signature = tuple(sorted(
        (_numeric(p["area_mm2"]), tuple(sorted(segment(curves[i]) for i in p["curves"])))
        for p in profiles
    ))
    frame = sketch["world_plane"]
    x, y = _vector(frame["x_dir"], 3), _vector(frame["y_dir"], 3)
    _vector(frame["origin"], 3)
    world = tuple(_numeric(frame["origin"][i] + origin[0]*x[i] + origin[1]*y[i])
                  for i in range(3))
    return (x, y, signature), world


def _describe(detail, sketches, params, positions):
    definition = detail["definition"]
    kind = detail["type_name"]
    operation = definition["operation"]
    if operation not in ("cut", "join"):
        raise ValueError("Not a repeatable body operation")
    targets = definition.get("targets", definition.get("participants", [definition.get("body")]))
    if not isinstance(targets, list) or len(targets) != 1 or targets[0] in (None, "*"):
        raise ValueError("Ambiguous target body")
    inputs = []
    for item in detail["inputs"]:
        p = params[item["param"]]
        if p.get("error"):
            raise ValueError("Unresolved feature parameter")
        expression = p.get("expression")
        refs = sorted(set(re.findall(r"\b[A-Za-z_][A-Za-z_0-9]*\b", str(expression))) & params.keys())
        _numeric(p["value"])  # Validate; retain exact native value as evidence.
        inputs.append({"id": p["name"], "label": item["label"], "unit": p["unit"],
                       "value": p["value"], "expression": expression,
                       "referenced_parameter_names": refs})
    # Placement inputs must not split otherwise identical cutter shapes.
    shape_labels = {
        "ExtrudeFeature": {"Distance"},
        "CylinderFeature": {"Radius", "Height"},
        "ConeFeature": {"Radius", "Top radius", "Height"},
    }[kind]
    dimensions = tuple(sorted((p["label"], p["unit"], _numeric(p["value"])) for p in inputs
                              if p["label"] in shape_labels))
    if {d[0] for d in dimensions} != shape_labels or len(dimensions) != len(shape_labels):
        raise ValueError("Missing or duplicate required shape dimensions")
    if any(d[1] != "mm" for d in dimensions):
        raise ValueError("Unsupported shape dimension unit")
    sketch_id = None
    if kind == "ExtrudeFeature":
        if definition["profiles"] != {"type": "all"}:
            raise ValueError("Selective extrusion profile")
        sketch_id = definition["sketch"]
        shape, location = _profile(sketches[sketch_id])
        extent = definition["extent"]
        if extent.get("through_all") or extent.get("direction") not in ("positive", "negative", "symmetric"):
            raise ValueError("Unsupported extrusion extent")
        shape = (shape, extent["direction"], extent.get("convention"), extent.get("through_all"))
    else:
        shape = _vector(definition["axis"], 3)
        if shape not in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), (0, -1, 0), (0, 0, -1)):
            raise ValueError("Unsupported primitive axis")
        location = _vector([evaluate(v, params) for v in definition["base"]], 3)
    key = json.dumps((kind, definition["component"], targets, operation, dimensions, shape),
                     sort_keys=True)
    row = {"feature_id": detail["id"], "name": detail["name"], "kind": kind,
           "component": definition["component"],
           "history_index": positions[detail["id"]], "sketch_id": sketch_id,
           "position": location, "operation": operation, "target": targets[0],
           "warning": detail.get("warning"), "inputs": inputs,
           "placement_expressions": definition.get("base")}
    return key, row


def _runs(rows):
    runs = []
    for axis in range(3):
        lanes = defaultdict(list)
        for row in rows:
            lanes[tuple(v for i, v in enumerate(row["position"]) if i != axis)].append(row)
        for lane in lanes.values():
            lane.sort(key=lambda r: r["position"][axis])
            start = 0
            while start + 2 < len(lane):
                pitch = _numeric(lane[start+1]["position"][axis] - lane[start]["position"][axis])
                end = start + 2
                while pitch > 0 and end < len(lane):
                    gap = lane[end]["position"][axis] - lane[end-1]["position"][axis]
                    if abs(gap - pitch) > 0.000002:
                        break
                    end += 1
                if end - start >= 3:
                    members = lane[start:end]
                    indexes = sorted(r["history_index"] for r in members)
                    contiguous = indexes == list(range(indexes[0], indexes[-1]+1))
                    primitive = members[0]["kind"] != "ExtrudeFeature"
                    clean = not any(r["warning"] for r in members)
                    seed_first = members[0]["history_index"] == indexes[0]
                    proposed = primitive and contiguous and clean and seed_first and members[0]["operation"] == "cut"
                    runs.append({
                        "feature_ids": [r["feature_id"] for r in members],
                        "axis": "XYZ"[axis], "pitch_mm": pitch, "count": len(members),
                        "placement_midpoint_mm": (members[0]["position"][axis] +
                                                  members[-1]["position"][axis])/2,
                        "contiguous_feature_history": contiguous,
                        "proposal": ("review_native_rectangular_pattern" if proposed
                                     else "review_history_and_forge_capability"),
                        "count_policy": "fixed observed count; dynamic count not qualified",
                        "forge_candidate": {
                            "method": "body.rectangular_pattern",
                            "seed_feature_id": members[0]["feature_id"],
                            "count": len(members), "spacing": pitch,
                            "direction": [int(i == axis) for i in range(3)],
                        } if proposed else None,
                    })
                start = max(start+1, end-1)
    return runs


def _shared_values(rows):
    groups = defaultdict(set)
    for row in rows:
        for p in row["inputs"]:
            groups[(p["label"], p["unit"], p["value"])].add(p["id"])
    return [{"label": k[0], "unit": k[1], "value": k[2], "parameter_ids": sorted(v)}
            for k, v in sorted(groups.items()) if len(v) > 1]

