"""Observed native pattern evidence, separate from inferred modeling hints."""


def observations(snapshot):
    rows = []
    for feature in snapshot["features"]:
        summary = feature["summary"]
        if summary.get("type") == "RectangularPatternFeature":
            detail = feature["detail"]
            rows.append({"kind": "native_rectangular_feature_pattern", "id": summary["id"],
                         "name": summary["name"], "definition": detail["definition"] if detail else None,
                         "suppressed": summary.get("suppressed", False),
                         "rolled_back": summary.get("rolled_back", False),
                         "evidence": feature["evidence"]})
    for sketch in snapshot["sketches"]:
        detail = sketch["detail"]
        if detail is None:
            continue
        constraints = [c for c in detail.get("constraints", [])
                       if c.get("type") in ("pattern_point", "pattern_radius")]
        if constraints:
            rows.append({"kind": "native_sketch_pattern_constraints", "id": detail["id"],
                         "name": detail["name"], "constraints": constraints,
                         "evidence": sketch["evidence"]})
    return rows
