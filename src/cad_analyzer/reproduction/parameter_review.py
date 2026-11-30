"""Qualify a separately generated shared-diameter review candidate."""
import ast
import json
import math
from pathlib import Path

from ..adapters.solidcraft import capture, sha256, write_json
from ..adapters.solidcraft_previews import preview
from ..adapters.solidcraft_snapshot import load_snapshot
from .health import warning_inventory
from .parametric import generate_combined_candidate, propose_sharing
from .runner import reproduce
from .profile_series import compact_profiles, compact_mirrors


MAX_FAMILIES = 4
TEST_DELTA_MM = 0.1
SELECTION_POLICY = "largest family, smallest diameter, stable feature order; up to four disjoint families"


def review_parameters(native: Path, snapshot: dict, recognition: dict,
                      baseline: Path, out: Path, *, cli="solidcraft-cli") -> dict:
    """Automatically combine supported families and independently qualify their edits."""
    digest = snapshot["source"]["sha256"]
    if sha256(native) != digest:
        raise ValueError("Native source differs from captured snapshot")
    baseline_result = json.loads((baseline / "reproduction.json").read_text())
    if baseline_result["source_sha256"] != digest:
        raise ValueError("Independent baseline belongs to another native source")
    out.mkdir(parents=True, exist_ok=False)
    result = {
        "schema": "forge-parameter-review/1",
        "source_sha256": digest,
        "status": "blocked",
        "stage": "selection",
        "selection_policy": SELECTION_POLICY,
        "test_delta_mm": TEST_DELTA_MM,
        "proposals": [],
        "selected_families": [],
        "edit_trials": [],
        "profile_series": [],
        "mirrored_profiles": [],
    }
    try:
        if baseline_result["status"] != "pass":
            result["reason"] = "Independent reproduction did not pass"
        else:
            mapping = json.loads((baseline / "mapping.json").read_text())
            proposals = propose_sharing(snapshot, recognition, mapping)
            proposals.sort(key=lambda p: (-len(p["fields"]), p["default_mm"], p["feature_ids"]))
            result["proposals"] = proposals
            selected = select_families(proposals)
            result["selected_families"] = selected
            original = (baseline / "model.py").read_text(encoding="utf-8")
            compact, series = compact_profiles(original, snapshot, mapping)
            _, mirrors = compact_mirrors(compact, snapshot, mapping)
            result["mirrored_profiles"] = mirrors
            result["profile_series"] = series
            if not selected and not series and not mirrors:
                result.update(status="no_candidate", reason="No supported parameter family or reusable profile series")
            else:
                _qualify_families(native, snapshot, baseline, out, result, cli)
    except Exception as exc:
        result.update(status="blocked", reason=f"{type(exc).__name__}: {exc}")
    if sha256(native) != digest:
        raise RuntimeError("Source changed during automatic parameter review")
    result["source_unchanged"] = True
    write_json(out / "review.json", result)
    return result


def select_families(proposals):
    """Select a bounded, disjoint prefix in deterministic priority order."""
    selected, features, fields, names = [], set(), set(), set()
    for proposal in proposals:
        ids = set(proposal["feature_ids"])
        members = set(proposal["fields"])
        name = proposal["parameter"]
        if features & ids or fields & members or name in names:
            continue
        selected.append(proposal)
        features.update(ids)
        fields.update(members)
        names.add(name)
        if len(selected) == MAX_FAMILIES:
            break
    return selected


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


def _qualify_families(native, snapshot, baseline, out, result, cli):
    selected = result["selected_families"]
    result["stage"] = "default"
    if selected:
        result["proposal"] = selected[0]
        result["feature_ids"] = selected[0]["feature_ids"]
    default = reproduce(native, snapshot, out / "default", cli=cli,
                        shared_diameter_proposals=selected, compact_profile_series=bool(result["profile_series"] or result["mirrored_profiles"]))
    result["default_reproduction"] = default
    if default["status"] != "pass":
        result.update(status=default["status"],
                      reason=default.get("reason", "Default geometry did not pass"))
        return
    original = (baseline / "model.py").read_text(encoding="utf-8")
    candidate = (out / "default/model.py").read_text(encoding="utf-8")
    mapping = json.loads((baseline / "mapping.json").read_text())
    expected = generate_combined_candidate(original, selected)
    expected, series = compact_profiles(expected, snapshot, mapping)
    expected, mirrors = compact_mirrors(expected, snapshot, mapping)
    if candidate != expected:
        raise ValueError("Default candidate is not the selected baseline rewrite")
    result.update(baseline_fields=_fields(original), candidate_fields=_fields(candidate),
                  baseline_lines=len(original.splitlines()), candidate_lines=len(candidate.splitlines()),
                  profile_series=series, mirrored_profiles=mirrors,
                  profile_edit_qualification="not_tested" if series or mirrors else "not_applicable")
    if series or mirrors:
        result["profile_default_geometry"] = "pass"
    if not selected:
        result.update(status="pass", stage="complete")
        return
    before = json.loads((out / "default/snapshot.json").read_text())
    result["stage"] = "edit"
    for index, proposal in enumerate(selected):
        old = proposal["default_mm"]
        new = round(old + TEST_DELTA_MM, 10)
        name = proposal["parameter"]
        path = "edit" if index == 0 else "edits/" + name
        trial = {"parameter": name, "feature_ids": proposal["feature_ids"],
                 "path": path, "old_diameter_mm": old, "new_diameter_mm": new}
        try:
            edited = generate_combined_candidate(original, selected, edits={name: new})
            edited, edit_series = compact_profiles(edited, snapshot, mapping)
            edited, edit_mirrors = compact_mirrors(edited, snapshot, mapping)
            if [r["sketch_ids"] for r in edit_mirrors] != [r["sketch_ids"] for r in mirrors]:
                raise ValueError("Edited source changed recognized mirrored profiles")
            if [r["sketch_ids"] for r in edit_series] != [r["sketch_ids"] for r in series]:
                raise ValueError("Edited source changed recognized profile series")
            after = _replay_edit(edited, out / path, cli)
            trial.update(compare_diameter_edit(
                snapshot, before, after, proposal["feature_ids"], old, new
            ))
            trial["candidate_sha256"] = sha256(out / path / "model.sc")
        except Exception as exc:
            trial.update(status="blocked", reason=f"{type(exc).__name__}: {exc}")
        result["edit_trials"].append(trial)
        if index == 0:
            result["edit"] = trial
    statuses = {trial["status"] for trial in result["edit_trials"]}
    result["status"] = "blocked" if "blocked" in statuses else (
        "pass" if statuses == {"pass"} else "different"
    )
    result["stage"] = "complete"


def _replay_edit(source, out, cli):
    from scpf import run_script
    from scpf.headless import run_document

    out.mkdir(parents=True)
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
