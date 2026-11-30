"""Exercise the actual project API on the current Middle Coupler."""
import hashlib
import json
import shutil
from zipfile import ZipFile

from cad_analyzer.project import build_project


def qualify(source, folder):
    """Build the checkpoint with automatic selection once and verify its publication evidence."""
    project = folder / "project"
    owner = project / "analysis/middle-coupler/revisions"
    owner.mkdir(parents=True)
    shutil.copyfile(source, owner / "001-baseline.sc")
    site = folder / "site-source"
    build_project(project, site, forge_reproduction=["middle-coupler"])
    data = site / "static/data/middle-coupler/001-baseline"
    root = data / "reproduction"
    review = root / "parametric"
    result = json.loads((review / "review.json").read_text())
    print("PARAMETRIC_CASE", json.dumps(result), flush=True)
    assert result["status"] == "pass", result
    assert result["proposal"]["feature_ids"] == [15, 18]
    assert result["test_delta_mm"] == 0.1
    assert len(result["proposals"]) == len(result["selected_families"]) == 4
    assert [p["feature_ids"] for p in result["selected_families"]] == [[15,18], [16,19], [17,20], [13,14]]
    assert len(result["edit_trials"]) == 4
    assert all(t["status"] == "pass" for t in result["edit_trials"]), result["edit_trials"]
    assert abs(result["proposal"]["default_mm"] - 3.4) < 1e-8
    assert result["baseline_fields"] == 66 and result["candidate_fields"] == 30
    assert result["baseline_lines"] - result["candidate_lines"] >= 265
    mirror, = result["mirrored_profiles"]
    assert mirror["sketch_ids"] == [5, 7, 9, 11]
    assert mirror["extrude_ids"] == [6, 8, 10, 12]
    assert mirror["sign_transforms"] == [[1,1], [1,-1], [-1,1], [-1,-1]]
    assert mirror["maximum_match_residual_mm"] <= 1e-10
    series, = result["profile_series"]
    assert series["count"] == 16
    assert series["sketch_ids"] == list(range(25, 56, 2))
    assert series["extrude_ids"] == list(range(26, 57, 2))
    assert series["maximum_fit_residual_mm"] <= 1e-10
    assert result["profile_default_geometry"] == "pass"
    assert result["profile_edit_qualification"] == "not_tested"
    assert "for slice_index in range(16):" in (review / "default/model.py").read_text()
    assert result["default_reproduction"]["surface_status"] == "pass"
    assert result["source_unchanged"]
    assert result["edit"]["observed_radii_mm"] == [1.75, 1.75]
    rows = json.loads((site / "static/data/project.json").read_text())["analyses"]
    assert len(rows) == 1 and rows[0]["forge_parameter_review"] == "pass"
    assert rows[0]["forge_reproduction"] == "pass"
    assert rows[0]["sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    text = (site / "content/analysis/middle-coupler/001-baseline-reproduction/index.md").read_text()
    assert "Parametric review candidate" in text
    assert "Controlled diameter edit" in text
    assert "Progressive profile compaction" in text
    assert "Mirrored profile reuse" in text
    assert "cut_15_18_diameter" in text
    assert "parametric/default/model.py" in text
    assert "parametric/edit/model.sc" in text
    with ZipFile(data / "analysis.zip") as archive:
        for path in ("review.json", "default/model.py", "edit/model.py"):
            assert archive.read("reproduction/parametric/" + path) == (review / path).read_bytes()
        for trial in result["edit_trials"]:
            path = trial["path"] + "/model.py"
            assert archive.read("reproduction/parametric/" + path) == (review / path).read_bytes()
            assert "parametric/" + path in text
        assert not any(name.endswith(".sc") for name in archive.namelist())
    return data
