"""Qualify native feature/sketch patterns and a conservative hint on real evidence."""
import math
from pathlib import Path
import sys

from cad_analyzer.model import read_json
from modules.ci.probe import run_probe
from cad_analyzer.reporting import report
from cad_analyzer.adapters.solidcraft import write_json


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=False)
    fixtures = Path("tests/fixtures/patterns")
    expected = read_json(fixtures / "expected.json")
    summary = []
    for name, contract in expected["strategies"].items():
        root = out / name
        run_probe(root, fixtures / (name + ".json"), "solidcraft-cli")
        snapshot = report(root / "001-design/capture", root / "report")
        hints = read_json(root / "report/hints.json")
        features = snapshot["features"]
        cuts = [f for f in features if f["detail"] and f["detail"]["definition"].get("operation") == "cut"]
        assert len(cuts) == contract["cut_features"], (name, cuts)
        assert len(features) == contract["total_features"], (name, [f["summary"] for f in features])
        assert not any(f["summary"].get("error") for f in features)
        assert len(snapshot["bodies"]) == 1
        body = snapshot["bodies"][0]
        assert math.isclose(body["volume_mm3"], expected["volume_mm3"], abs_tol=1e-6), (name, body)
        assert body["bbox"] == expected["bbox"], (name, body["bbox"])
        assert body["faces"] == expected["faces"], (name, body["faces"])
        native_patterns = read_json(root / "report/patterns.json")
        assert [row["kind"] for row in native_patterns] == contract["native_patterns"], (name, native_patterns)
        if name == "feature-pattern":
            assert native_patterns[0]["definition"] is not None
        if name == "sketch-pattern":
            assert len(native_patterns[0]["constraints"]) == 4
        repeated = [h for h in hints if h["rule"] == "feature.repeated_circle_cuts"]
        assert bool(repeated) == contract["hint"], (name, hints)
        if repeated:
            facts = repeated[0]["facts"]
            assert facts["count"] == expected["holes"]
            assert math.isclose(facts["spacing_mm"], expected["spacing_mm"], abs_tol=1e-6)
            assert math.isclose(facts["diameter_mm"], expected["diameter_mm"], abs_tol=1e-6)
        row = {"strategy": name, "features": len(features), "cut_features": len(cuts),
               "volume_mm3": body["volume_mm3"], "bbox": body["bbox"], "faces": body.get("faces"),
               "pattern_hint": bool(repeated), "native_patterns": [row["kind"] for row in native_patterns], "timeline": [f["summary"] for f in features]}
        summary.append(row)
        print(row, flush=True)
    write_json(out / "comparison.json", summary)


if __name__ == "__main__":
    main()
