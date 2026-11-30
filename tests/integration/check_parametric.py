"""Qualify one explicit diameter-sharing edit on the actual current Middle Coupler."""
import ast
import json

from cad_analyzer.adapters.solidcraft import capture, sha256, write_json
from cad_analyzer.adapters.solidcraft_snapshot import load_snapshot
from cad_analyzer.reproduction.parametric import generate_candidate
from cad_analyzer.reproduction.runner import reproduce
from cad_analyzer.reproduction.health import warning_inventory


def qualify(source, snapshot, folder):
    """Retain a separately verified candidate and evidence of a controlled edit."""
    from scpf import run_script
    from scpf.headless import run_document

    native_hash = sha256(source)
    base = folder / "reproduction"
    out = folder / "shared-diameter"
    result = reproduce(source, snapshot, out, shared_diameter_features=(15, 18))
    assert result["status"] == "pass", result
    assert result["shared_diameter"]["feature_ids"] == [15, 18]
    proposal = result["shared_diameter"]
    assert abs(proposal["default_mm"] - 3.4) < 1e-8
    original = (base / "model.py").read_text(encoding="utf-8")
    candidate = (out / "model.py").read_text(encoding="utf-8")
    assert _fields(original) - _fields(candidate) == 1
    edited_source = generate_candidate(original, proposal, diameter_mm=3.5)
    edited = folder / "shared-diameter-edit"
    edited.mkdir()
    model = edited / "model.py"
    model.write_text(edited_source, encoding="utf-8")
    compiled = run_script(model)
    write_json(edited / "compiled.json", compiled)
    rebuilt = edited / "model.sc"
    run_document(compiled, save=rebuilt, results_out=edited / "results.json",
                 replay_log_out=edited / "replay-log.json")
    capture(rebuilt, edited / "capture")
    after = load_snapshot(edited / "capture")
    write_json(edited / "snapshot.json", after)
    before = json.loads((out / "snapshot.json").read_text())
    indices = [i for i, row in enumerate(snapshot["features"])
               if row["detail"]["id"] in proposal["feature_ids"]]
    inputs_before = _inputs(before)
    inputs_after = _inputs(after)
    expected = [dict(row) for row in inputs_before]
    for i in indices:
        assert abs(expected[i]["Radius"] - 1.7) < 1e-8
        expected[i]["Radius"] = 1.75
    a, b = before["bodies"][0], after["bodies"][0]
    checks = {
        "feature_types_unchanged": [r["summary"]["type"] for r in before["features"]]
            == [r["summary"]["type"] for r in after["features"]],
        "both_selected_radii_follow_parameter": len(indices) == 2 and all(
            abs(inputs_after[i]["Radius"] - 1.75) < 1e-8 for i in indices),
        "other_feature_inputs_unchanged": len(expected) == len(inputs_after) and all(
            x.keys() == y.keys() and all(abs(x[k] - y[k]) < 1e-8 for k in x)
            for x, y in zip(expected, inputs_after)),
        "primitive_placements_unchanged": _placements(before) == _placements(after),
        "warning_inventory_unchanged": warning_inventory(before) == warning_inventory(after),
        "body_closed": b["closed"] is True,
        "body_and_shell_counts_unchanged": len(before["bodies"]) == len(after["bodies"])
            and a["kernel"]["shells"] == b["kernel"]["shells"],
        "volume_decreases": b["volume_mm3"] < a["volume_mm3"],
        "source_unchanged": sha256(source) == native_hash,
    }
    evidence = {
        "status": "pass" if all(checks.values()) else "different",
        "source_sha256": native_hash,
        "proposal": proposal,
        "baseline_fields": _fields(original),
        "candidate_fields": _fields(candidate),
        "default_reproduction": result,
        "edit": {"old_diameter_mm": 3.4, "new_diameter_mm": 3.5,
                 "observed_radii_mm": [inputs_after[i]["Radius"] for i in indices],
                 "volume_before_mm3": a["volume_mm3"], "volume_after_mm3": b["volume_mm3"],
                 "checks": checks},
    }
    write_json(folder / "parametric-qualification.json", evidence)
    print("PARAMETRIC_CASE", json.dumps(evidence), flush=True)
    assert evidence["status"] == "pass", evidence


def _fields(source):
    model = next(node for node in ast.parse(source).body if isinstance(node, ast.ClassDef))
    return sum(isinstance(node, ast.Assign) for node in model.body)


def _inputs(snapshot):
    params = {p["name"]: p["value"] for p in snapshot["parameters"]}
    return [{i["label"]: params[i["param"]] for i in row["detail"]["inputs"]}
            for row in snapshot["features"]]


def _placements(snapshot):
    return [row["detail"]["definition"].get("base") for row in snapshot["features"]]
