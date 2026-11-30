"""Qualify a separately generated shared-diameter review candidate."""
import ast
import json
import math
from pathlib import Path

from ..adapters.solidcraft import capture, sha256, write_json
from ..adapters.solidcraft_previews import preview
from ..adapters.solidcraft_snapshot import load_snapshot
from .health import warning_inventory
from .parametric import generate_candidate, propose_sharing
from .runner import reproduce


def review_parameters(native: Path, snapshot: dict, recognition: dict,
                      baseline: Path, out: Path, *, cli="solidcraft-cli") -> dict:
    """Choose one supported improvement automatically from existing evidence.

    Keep native work bounded to one family per checkpoint. Prefer the largest
    reduction in independent fields, then the smallest diameter, then IDs.
    A fixed +0.1 mm probe qualifies only that edit, not a design requirement.
    """
    digest = snapshot["source"]["sha256"]
    if sha256(native) != digest:
        raise ValueError("Native source differs from captured snapshot")
    baseline_result = json.loads((baseline / "reproduction.json").read_text())
    if baseline_result["source_sha256"] != digest:
        raise ValueError("Independent baseline belongs to another native source")
    proposals = []
    result = {
        "schema": "forge-parameter-review/1",
        "source_sha256": digest,
        "status": "blocked",
        "stage": "selection",
        "selection_policy": "largest family, smallest diameter, stable feature order; one trial",
        "test_delta_mm": 0.1,
        "proposals": proposals,
        "source_unchanged": True,
    }
    try:
        if baseline_result["status"] != "pass":
            result["reason"] = "Independent reproduction did not pass"
        else:
            mapping = json.loads((baseline / "mapping.json").read_text())
            proposals.extend(propose_sharing(snapshot, recognition, mapping))
            proposals.sort(key=lambda p: (-len(p["fields"]), p["default_mm"], p["feature_ids"]))
            if not proposals:
                result.update(status="no_candidate", reason="No supported shared diameter family")
            else:
                selected = proposals[0]
                result = qualify_shared_diameter(
                    native, snapshot, baseline, out,
                    feature_ids=selected["feature_ids"],
                    diameter_mm=round(selected["default_mm"] + 0.1, 10), cli=cli,
                )
                result.update(
                    selection_policy="largest family, smallest diameter, stable feature order; one trial",
                    test_delta_mm=0.1, proposals=proposals,
                )
    except Exception as exc:
        result.update(status="blocked", reason=f"{type(exc).__name__}: {exc}")
    if sha256(native) != digest:
        raise RuntimeError("Source changed during automatic parameter review")
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "review.json", result)
    return result


def qualify_shared_diameter(
    native: Path, snapshot: dict, baseline: Path, out: Path, *,
    feature_ids, diameter_mm: float, cli="solidcraft-cli",
) -> dict:
    """Verify default geometry and one explicit diameter increase separately.

    Only deterministic generated source is executed. A failed review never
    changes the independent baseline's verification status.
    """
    digest = snapshot["source"]["sha256"]
    if sha256(native) != digest:
        raise ValueError("Native source differs from captured snapshot")
    baseline_result = json.loads((baseline / "reproduction.json").read_text())
    if baseline_result["source_sha256"] != digest:
        raise ValueError("Independent baseline belongs to another native source")
    if (len(feature_ids) < 2 or any(type(i) is not int or i < 0 for i in feature_ids)
            or len(set(feature_ids)) != len(feature_ids)):
        raise ValueError("Select at least two unique native feature IDs")
    if (type(diameter_mm) not in (int, float) or not math.isfinite(diameter_mm)
            or diameter_mm <= 0):
        raise ValueError("Expected a finite positive edit diameter")
    out.mkdir(parents=True, exist_ok=False)
    result = {
        "schema": "forge-parameter-review/1",
        "source_sha256": digest,
        "status": "blocked",
        "stage": "default",
        "feature_ids": sorted(feature_ids),
        "edit": {"new_diameter_mm": diameter_mm},
    }
    try:
        if baseline_result["status"] != "pass":
            raise ValueError("A passing independent baseline is required")
        default = reproduce(native, snapshot, out / "default", cli=cli,
                            shared_diameter_features=feature_ids)
        result["default_reproduction"] = default
        if default["status"] != "pass":
            result["status"] = default["status"]
            result["reason"] = default.get("reason", "Default geometry did not pass")
        else:
            result["stage"] = "edit"
            proposal = default["shared_diameter"]
            old = proposal["default_mm"]
            if (type(diameter_mm) not in (int, float)
                    or not math.isfinite(diameter_mm) or diameter_mm <= old):
                raise ValueError("Controlled edit requires a finite diameter increase")
            original = (baseline / "model.py").read_text(encoding="utf-8")
            candidate = (out / "default/model.py").read_text(encoding="utf-8")
            result.update(proposal=proposal, baseline_fields=_fields(original),
                          candidate_fields=_fields(candidate))
            if candidate != generate_candidate(original, proposal):
                raise ValueError("Default candidate is not the selected baseline rewrite")
            edited = generate_candidate(original, proposal, diameter_mm=diameter_mm)
            after = _replay_edit(edited, out / "edit", cli)
            before = json.loads((out / "default/snapshot.json").read_text())
            result["edit"] = compare_diameter_edit(
                snapshot, before, after, proposal["feature_ids"], old, diameter_mm
            )
            result["status"] = result["edit"]["status"]
            result["stage"] = "complete"
    except Exception as exc:
        result.update(status="blocked", reason=f"{type(exc).__name__}: {exc}")
    if sha256(native) != digest:
        raise RuntimeError("Source changed during candidate qualification")
    result["source_unchanged"] = True
    write_json(out / "review.json", result)
    return result


def compare_diameter_edit(source, before, after, feature_ids, old_mm, new_mm):
    """Check selected radii and unchanged remaining measured inputs and placement."""
    indices = [i for i, row in enumerate(source["features"])
               if row["detail"]["id"] in feature_ids]
    expected, actual = _inputs(before), _inputs(after)
    valid = len(indices) == len(feature_ids) and len(indices) >= 2
    for i in indices:
        if i >= len(expected) or not _equal(expected[i].get("Radius"), old_mm / 2):
            valid = False
        else:
            expected[i]["Radius"] = new_mm / 2
    observed = [actual[i].get("Radius") for i in indices if i < len(actual)]
    a, b = before["bodies"], after["bodies"]
    single = len(a) == len(b) == 1
    checks = {
        "feature_types_unchanged": [r["summary"]["type"] for r in before["features"]]
            == [r["summary"]["type"] for r in after["features"]],
        "selected_radii_follow_parameter": valid and len(observed) == len(indices)
            and all(_equal(v, new_mm / 2) for v in observed),
        "feature_inputs_match_expected": valid and len(expected) == len(actual)
            and all(x.keys() == y.keys() and all(_equal(x[k], y[k]) for k in x)
                    for x, y in zip(expected, actual)),
        "primitive_placements_unchanged": _placements(before) == _placements(after),
        "warning_inventory_unchanged": warning_inventory(before) == warning_inventory(after),
        "body_closed": single and b[0]["closed"] is True,
        "body_and_shell_counts_unchanged": single
            and a[0]["kernel"]["shells"] == b[0]["kernel"]["shells"],
        "volume_decreases": single and b[0]["volume_mm3"] < a[0]["volume_mm3"],
    }
    return {
        "status": "pass" if all(checks.values()) else "different",
        "old_diameter_mm": old_mm,
        "new_diameter_mm": new_mm,
        "observed_radii_mm": observed,
        "volume_before_mm3": a[0]["volume_mm3"] if single else None,
        "volume_after_mm3": b[0]["volume_mm3"] if single else None,
        "checks": checks,
        "scope": "One controlled diameter increase; not arbitrary-edit qualification",
    }


def _replay_edit(source, out, cli):
    from scpf import run_script
    from scpf.headless import run_document

    out.mkdir()
    model = out / "model.py"
    model.write_text(source, encoding="utf-8")
    compiled = run_script(model)
    write_json(out / "compiled.json", compiled)
    rebuilt = out / "model.sc"
    run_document(compiled, save=rebuilt, results_out=out / "results.json",
                 replay_log_out=out / "replay-log.json", executable=cli)
    capture(rebuilt, out / "capture", cli=cli)
    snapshot = load_snapshot(out / "capture")
    write_json(out / "snapshot.json", snapshot)
    preview(rebuilt, out / "preview.png", cli)
    return snapshot


def _fields(source):
    model = next(node for node in ast.parse(source).body if isinstance(node, ast.ClassDef))
    return sum(isinstance(node, ast.Assign) for node in model.body)


def _inputs(snapshot):
    params = {p["name"]: p["value"] for p in snapshot["parameters"]}
    return [{i["label"]: params[i["param"]] for i in row["detail"]["inputs"]}
            for row in snapshot["features"]]


def _placements(snapshot):
    return [row["detail"]["definition"].get("base") for row in snapshot["features"]]


def _equal(left, right):
    if type(left) in (int, float) and type(right) in (int, float):
        return math.isfinite(left) and math.isfinite(right) and abs(left - right) < 1e-8
    return type(left) is type(right) and left == right
