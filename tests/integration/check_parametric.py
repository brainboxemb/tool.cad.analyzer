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
    assert result["baseline_fields"] - result["candidate_fields"] == 4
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
