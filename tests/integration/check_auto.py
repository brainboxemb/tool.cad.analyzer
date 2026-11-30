"""Assert full ID coverage on the native fixture reports, without known selectors."""
from pathlib import Path
import sys
from cad_analyzer.adapters.solidcraft_snapshot import load_snapshot
from cad_analyzer.model import read_json


def main():
    root = Path(sys.argv[1])
    captures = sorted(root.glob("**/capture/capture.json"))
    assert captures
    for path in captures:
        data = read_json(path)
        assert data["scope"] == "automatic"
        assert data["inspection_runtime_starts"] == 2
        snapshot = load_snapshot(path.parent)
        for section in ("features", "sketches"):
            assert all(item["detail"] is not None for item in snapshot[section])
        evidence = snapshot["coverage"]["evidence_files"]
        assert len(evidence) == data["request_count"]
        for item in snapshot["features"] + snapshot["sketches"]:
            assert evidence[item["evidence"][-1]]["file"] == "detail-responses.json"
        print(path.parent, len(snapshot["features"]), "features,", len(snapshot["sketches"]), "sketches; 2 batches")


if __name__ == "__main__":
    main()
