"""Qualify generic improvements on independent native designs.

Fixtures are native commands, not Forge recipes or modified Coupler snapshots.
Use the same installed production path for every fixture.
"""
import json
from pathlib import Path
import sys

from cad_analyzer.adapters.solidcraft import sha256
from cad_analyzer.reporting import report
from cad_analyzer.reproduction.parameter_review import review_parameters
from cad_analyzer.reproduction.runner import reproduce
from modules.ci.probe import run_probe


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/improvements"


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=False)
    expected = json.loads((FIXTURES / "expected.json").read_text())
    for name, contract in expected.items():
        folder = out / name
        run_probe(folder, FIXTURES / (name + ".json"), "solidcraft-cli")
        checkpoint = folder / "001-design"
        native = checkpoint / "model.sc"
        digest = sha256(native)
        snapshot = report(checkpoint / "capture", folder / "report")
        recognition = json.loads((folder / "report/recognition.json").read_text())
        baseline = folder / "reproduction"
        independent = reproduce(native, snapshot, baseline)
        assert independent["status"] == "pass", (name, independent)
        result = review_parameters(
            native, snapshot, recognition, baseline, baseline / "parametric",
        )
        print("GENERALIZATION_CASE", name, json.dumps(result), flush=True)
        assert sha256(native) == digest
        assert result["source_sha256"] == digest and result["source_unchanged"]
        assert result["status"] == "pass", (name, result)
        assert result["default_reproduction"]["status"] == "pass"
        assert result["default_reproduction"]["surface_status"] == "pass"
        assert result["default_reproduction"]["surface_max_mm"] <= 0.05
        assert len(result["selected_families"]) == contract["diameter_families"]
        assert len(result["edit_trials"]) == contract["diameter_families"]
        assert all(trial["status"] == "pass" for trial in result["edit_trials"])
        assert [len(p["feature_ids"]) for p in result["selected_families"]] == contract["diameter_counts"]
        assert [run["count"] for run in result["profile_series"]] == contract["progressive_counts"]
        assert [run["count"] for run in result["mirrored_profiles"]] == contract["mirrored_counts"]
        assert result["candidate_fields"] < result["baseline_fields"] or (
            result["candidate_lines"] < result["baseline_lines"]
        )
        if contract["progressive_counts"] or contract["mirrored_counts"]:
            assert result["profile_edit_qualification"] == "not_tested"
            assert result["profile_default_geometry"] == "pass"


if __name__ == "__main__":
    main()
