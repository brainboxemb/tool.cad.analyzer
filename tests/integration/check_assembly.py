"""Native qualification of shared definitions and nested transform composition."""
from pathlib import Path
import sys

from cad_analyzer.model import read_json
from modules.ci.probe import run_probe
from cad_analyzer.reporting import trajectory


def main():
    root = Path(sys.argv[1])
    fixtures = Path("tests/fixtures/assembly")
    run_probe(root / "probe", fixtures / "checkpoints.json", "solidcraft-cli")
    trajectory(root / "probe", root / "report")
    expected = read_json(fixtures / "expected.json")
    revisions = read_json(root / "probe/revisions.json")
    assert len(revisions) == len(expected["checkpoints"])
    for i, (row, want) in enumerate(zip(revisions, expected["checkpoints"])):
        folder = root / "report" / row["revision"]
        a = read_json(folder / "assembly.json")
        assert len(a["definitions"]) == expected["definitions"], a
        assert len(a["placements"]) == want["placements"], a
        assert len(a["world_paths"]) == want["paths"], a
        block = next(d for d in a["definitions"] if d["name"] == "Block")
        assert block["bodies"] == ["Block body"], block
        paths = [p for p in a["world_paths"] if p["component"] == block["id"]]
        origins = sorted([[round(r[3], 6) for r in p["world_matrix"][:3]] for p in paths])
        assert origins == want["block_origins"], (row["revision"], origins, want)
        if i >= 2:
            assert len({p["occurrence"] for p in paths}) == 1
            assert len({tuple(p["path"]) for p in paths}) == 2
        if i == 2:
            delta = read_json(folder / "diff.json")["assembly"]
            assert len(delta["placements"]["added"]) == 1 and len(delta["world_paths"]["added"]) == 2, delta
            assert delta["definitions"]["added"] == []
        if i == 3:
            delta = read_json(folder / "diff.json")["assembly"]
            assert len(delta["placements"]["modified"]) == 1, delta
            assert len(delta["world_paths"]["modified"]) == 2, delta
        print(row["revision"], "definitions", len(a["definitions"]), "placements", len(a["placements"]), "paths", len(a["world_paths"]), "block origins", origins, flush=True)


if __name__ == "__main__":
    main()
