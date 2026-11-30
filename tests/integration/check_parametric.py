"""Exercise the reusable review stage on the actual current Middle Coupler."""
import json
from zipfile import ZipFile

from cad_analyzer.pages.reproduction import render_reproduction
from cad_analyzer.reporting.downloads import package_analysis
from cad_analyzer.reproduction.parameter_review import qualify_shared_diameter


def qualify(source, snapshot, folder):
    """Check default and edited geometry plus the portable publication evidence."""
    root = folder / "reproduction"
    out = root / "parametric"
    result = qualify_shared_diameter(
        source, snapshot, root, out, feature_ids=(15, 18), diameter_mm=3.5,
    )
    print("PARAMETRIC_CASE", json.dumps(result), flush=True)
    assert result["status"] == "pass", result
    assert result["proposal"]["feature_ids"] == [15, 18]
    assert abs(result["proposal"]["default_mm"] - 3.4) < 1e-8
    assert result["baseline_fields"] - result["candidate_fields"] == 1
    assert result["default_reproduction"]["surface_status"] == "pass"
    assert result["source_unchanged"]
    assert result["edit"]["observed_radii_mm"] == [1.75, 1.75]
    baseline = json.loads((root / "reproduction.json").read_text())
    text = render_reproduction(folder, "../../../data/current/model/", baseline)
    assert "Parametric review candidate" in text
    assert "Controlled diameter edit" in text
    assert "cut_15_18_diameter" in text
    assert "parametric/default/model.py" in text
    assert "parametric/edit/model.sc" in text
    # This fixture does not have a separate original preview. Use the existing
    # baseline reproduction preview only to exercise the portable archive.
    (folder / "preview.png").write_bytes((root / "preview.png").read_bytes())
    with ZipFile(package_analysis(folder)) as archive:
        for path in ("review.json", "default/model.py", "edit/model.py"):
            assert archive.read("reproduction/parametric/" + path) == (out / path).read_bytes()
        assert not any(name.endswith(".sc") for name in archive.namelist())
