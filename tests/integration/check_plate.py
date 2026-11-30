"""Semantic assertions on actual native checkpoints, independent of probe edits."""
import math
from pathlib import Path
import sys

from cad_analyzer.model import read_json
from cad_analyzer.reporting import trajectory


def main():
    root, out = map(Path, sys.argv[1:])
    trajectory(root, out)
    expected = read_json(Path("tests/fixtures/plate/expected.json"))
    rows = read_json(root / "revisions.json")
    assert len(rows) == len(expected["volumes"])
    for i, row in enumerate(rows):
        snapshot = read_json(out / row["revision"] / "snapshot.json")
        assert [f["summary"]["id"] for f in snapshot["features"]] == expected["feature_ids"][i]
        assert len(snapshot["bodies"]) == 1
        assert math.isclose(snapshot["bodies"][0]["volume_mm3"], expected["volumes"][i], abs_tol=1e-6)
        assert next(p["value"] for p in snapshot["parameters"] if p["name"] == "thickness") == expected["thickness"][i]
        assert not any(f["summary"].get("error") for f in snapshot["features"])
        if i:
            delta = read_json(out / row["revision"] / "diff.json")
            if i == 1:
                assert delta["features"]["added"] == [3, 4]
                assert snapshot["features"][-1]["detail"]["definition"]["extent"]["through_all"] is True
            if i == 2:
                assert any(x["identity"] == "thickness" and x["fields"]["value"]["after"] == 6 for x in delta["parameters"]["modified"])
            if i == 3:
                assert delta["features"]["added"] == delta["features"]["removed"] == []
                assert delta["features"]["modified"][0]["identity"] == expected["cut_id"]
                assert delta["features"]["modified"][0]["fields"]["name"]["after"] == "Mounting cut"
                assert not delta["bodies"]["measurement_changes"]
            if i == 4:
                assert delta["features"]["modified"][0]["fields"]["suppressed"]["after"] is True
        print(row["revision"], "volume", snapshot["bodies"][0]["volume_mm3"], "features", expected["feature_ids"][i])


if __name__ == "__main__":
    main()
