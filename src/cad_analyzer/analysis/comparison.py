"""Compare explicitly related saved checkpoints; no inferred cross-document identity."""
from __future__ import annotations

import math

from ..model import indexed
from .rules import repeated_cut_hints
from .assembly import inventory


def compare(before, after):
    """Caller must establish checkpoint lineage. Native IDs are local to it."""
    if before["source"]["engine"] != after["source"]["engine"] or before["source"]["version"] != after["source"]["version"]:
        raise ValueError("Cannot compare captures from different engine versions")
    a, b = feature_rows(before), feature_rows(after)
    feature_changes = changes(a, b, "id")
    old_order, new_order = [x["id"] for x in a], [x["id"] for x in b]
    common = set(old_order) & set(new_order)
    feature_changes["relative_order_changed"] = [i for i in old_order if i in common] != [i for i in new_order if i in common]
    # Compare detail definitions only where both checkpoints captured them.
    da = {x["summary"]["id"]: x["detail"] for x in before["features"] if x["detail"] is not None}
    db = {x["summary"]["id"]: x["detail"] for x in after["features"] if x["detail"] is not None}
    definitions = [{"id": i, "before": da[i]["definition"], "after": db[i]["definition"]}
                   for i in da if i in db and da[i]["definition"] != db[i]["definition"]]
    bodies_a = indexed(before["bodies"], "name")
    bodies_b = indexed(after["bodies"], "name")
    measurements = []
    for name in bodies_a:
        if name not in bodies_b:
            continue
        fields = {}
        for field in ("volume_mm3", "bbox", "faces", "edges", "face_types"):
            x, y = bodies_a[name], bodies_b[name]
            if field in x and field in y and not measurement_equal(x[field], y[field]):
                fields[field] = {"before": x[field], "after": y[field]}
        if fields:
            measurements.append({"name": name, "fields": fields})
    old_assembly, new_assembly = inventory(before), inventory(after)
    old_paths = [dict(p, path_key="/".join(map(str, p["path"]))) for p in old_assembly["world_paths"]]
    new_paths = [dict(p, path_key="/".join(map(str, p["path"]))) for p in new_assembly["world_paths"]]
    return {
        "schema": "diff/0.1",
        "assembly": {"definitions": changes(old_assembly["definitions"], new_assembly["definitions"], "id"),
                     "placements": changes(old_assembly["placements"], new_assembly["placements"], "id"),
                     "world_paths": changes(old_paths, new_paths, "path_key")},
        "from_sha256": before["source"]["sha256"], "to_sha256": after["source"]["sha256"],
        "matching": {"features": "native id within caller-declared lineage",
                     "parameters": "name, not stable identity", "bodies": "name, not stable identity"},
        "features": feature_changes,
        "feature_definition_changes": definitions,
        "feature_definitions_compared": [i for i in da if i in db],
        "parameters": changes(before["parameters"], after["parameters"], "name"),
        "sketch_summaries": changes([x["summary"] for x in before["sketches"]], [x["summary"] for x in after["sketches"]], "id"),
        "bodies": {"added_names": [n for n in bodies_b if n not in bodies_a],
                   "removed_names": [n for n in bodies_a if n not in bodies_b],
                   "measurement_changes": measurements},
    }


def hints(snapshot):
    """Evidence-backed suggestions, not automatic repairs."""
    result = []
    for item in snapshot["sketches"]:
        detail = item["detail"]
        if detail is not None and detail.get("fully_constrained") is False and detail.get("dof", 0) > 0:
            result.append({"rule": "sketch.remaining_dof", "severity": "suggestion",
                           "entity": {"kind": "sketch", "id": detail["id"], "name": detail["name"]},
                           "message": f"Sketch has {detail['dof']} remaining degrees of freedom; review whether intentional.",
                           "evidence": item["evidence"], "confidence": "observed"})
    for item in snapshot["features"]:
        row = item["summary"]
        for key in ("error", "warning"):
            if row.get(key):
                result.append({"rule": "feature." + key, "severity": key,
                               "entity": {"kind": "feature", "id": row["id"], "name": row["name"]},
                               "message": str(row[key]), "evidence": item["evidence"], "confidence": "observed"})
    return result + repeated_cut_hints(snapshot)


def changes(before, after, key):
    old, new = indexed(before, key), indexed(after, key)
    added = [i for i in new if i not in old]
    removed = [i for i in old if i not in new]
    modified = []
    for identity in old:
        if identity in new:
            a, b = old[identity], new[identity]
            fields = {}
            for field in sorted(a.keys() | b.keys()):
                # Distinguish an absent field from a captured null value.
                if (field in a) != (field in b) or a.get(field) != b.get(field):
                    fields[field] = {"before": a.get(field), "after": b.get(field),
                                     "before_present": field in a, "after_present": field in b}
            if fields:
                modified.append({"identity": identity, "fields": fields})
    return {"added": added, "removed": removed, "modified": modified}


def feature_rows(snapshot):
    rows = []
    for item in snapshot["features"]:
        row = dict(item["summary"])
        for flag in ("suppressed", "rolled_back"):
            row.setdefault(flag, False)  # Omitted false is the native timeline summary contract.
        rows.append(row)
    return rows


def measurement_equal(a, b):
    if isinstance(a, (int, float)) and not isinstance(a, bool) and isinstance(b, (int, float)) and not isinstance(b, bool):
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-8)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(measurement_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(measurement_equal(x, y) for x, y in zip(a, b))
    return a == b
