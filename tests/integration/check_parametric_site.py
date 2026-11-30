"""Check rendered candidate links and evidence without running CAD."""
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile


def main():
    site = Path(sys.argv[1])
    row, = json.loads((site / "data/project.json").read_text())["analyses"]
    assert row["forge_reproduction"] == row["forge_parameter_review"] == "pass"
    data = site / "data/middle-coupler/001-baseline"
    root = data / "reproduction/parametric"
    result = json.loads((root / "review.json").read_text())
    assert result["source_sha256"] == row["sha256"]
    assert result["default_reproduction"]["candidate_sha256"] == hashlib.sha256(
        (root / "default/model.sc").read_bytes()
    ).hexdigest()
    detail = (site / "analysis/middle-coupler/001-baseline-reproduction/index.html").read_text()
    assert "Parametric review candidate" in detail
    assert "Controlled diameter edit" in detail
    assert "Progressive profile compaction" in detail
    assert "Mirrored profile reuse" in detail
    assert "slice_index" in detail
    assert "cut_15_18_diameter" in detail
    with ZipFile(data / "analysis.zip") as archive:
        for path in ("review.json", "default/model.py", "edit/model.py",
                     "default/preview.png", "edit/preview.png"):
            assert "parametric/" + path in detail
            assert archive.read("reproduction/parametric/" + path) == (root / path).read_bytes()
        for part in ["default", *(t["path"] for t in result["edit_trials"])]:
            assert archive.read(f"reproduction/parametric/{part}/model.py") == (root / part / "model.py").read_bytes()
            assert (root / part / "model.sc").is_file()
            assert f"parametric/{part}/model.sc" in detail
    print("PARAMETRIC_SITE_VERIFIED", row["sha256"], flush=True)


if __name__ == "__main__":
    main()
