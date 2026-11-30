"""Measurement screening using the external CAD verification library."""
from .health import warning_inventory


def compare(before, after):
    from cad_verification import compare_bounds, compare_scalar, compare_vector, VerificationFailure
    checks = []
    a, b = before["bodies"], after["bodies"]
    def record(label, ok, expected, actual):
        checks.append({"label": label, "pass": ok, "expected": expected, "actual": actual})
    def numeric(label, fun, expected, actual, tol, *args):
        try:
            fun(*args, tol)
        except VerificationFailure:
            ok = False
        else:
            ok = True
        record(label, ok, expected, actual)
    record("body count", len(a) == len(b), len(a), len(b))
    if len(a) == len(b) == 1:
        a, b = a[0], b[0]
        record("closed", a["closed"] is True and b["closed"] is True, a["closed"], b["closed"])
        numeric("bounds", compare_bounds, a["bbox"], b["bbox"], 0.001,
                a["bbox"]["min"], a["bbox"]["max"], b["bbox"]["min"], b["bbox"]["max"])
        for key, tol in (("volume_mm3",0.01),("area_mm2",0.01)):
            numeric(key, compare_scalar, a[key], b[key], tol, a[key], b[key])
        numeric("center_of_mass", compare_vector, a["center_of_mass"], b["center_of_mass"], 0.001,
                a["center_of_mass"], b["center_of_mass"])
        record("face types", a["face_types"] == b["face_types"], a["face_types"], b["face_types"])
    types = lambda s: [x["summary"]["type"] for x in s["features"]]
    record("ordered feature types", types(before) == types(after), types(before), types(after))
    source_warnings, candidate_warnings = warning_inventory(before), warning_inventory(after)
    record("native warning inventory", source_warnings == candidate_warnings, source_warnings, candidate_warnings)
    if len(before["bodies"]) == len(after["bodies"]) == 1:
        a, b = before["bodies"][0]["kernel"]["shells"], after["bodies"][0]["kernel"]["shells"]
        record("kernel shell count", a == b, a, b)
    return {"status": "pass" if all(c["pass"] for c in checks) else "different",
            "scope": "measurement and history screening; not full geometric equivalence",
            "checks": checks}
