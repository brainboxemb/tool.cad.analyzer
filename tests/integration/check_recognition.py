"""Qualify the installed analyzer on the exact reconstruction experiment inputs."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen


CASES = {
    "middle-coupler-current": (
        "brainboxemb/2026-011-03.cad.solidcraft-model-dev",
        "989844e4085b0f1e0436e4b80b9b328320712a2a",
        "models/middle-coupler/revisions/001-baseline.sc",
        "98d8b9768b8e27d8d4b4670709321a0dfa147a7ad61e5055c25eb2c657de4907",
        54,
    ),
    "wall-hook": (
        "brainboxemb/2026-011-03.cad.solidcraft-model-dev",
        "97260d996514e87284e37c6af18899ad584b75a7",
        "main/wall-hook/001-baseline/model.sc",
        "bf6a012eb397cf808d6561be4a27cc2a4a6462f98ab148d40b6d5dc3b7ff673e",
        12,
    ),
    "center-coupler": (
        "brainboxemb/2026-011-02.cad.solidcraft",
        "0d2c16932366544ad0dfc330647e9e60d170c967",
        "dev/models/hub75-frame-coupler-center/model.sc",
        "ffd73043cddb32ecb3883d03471cc0e2fa37a4c8adbcdd9c9163523af0b3035b",
        30,
    ),
    "middle-coupler-historical": (
        "brainboxemb/2026-011-02.cad.solidcraft",
        "e510a554cd7effb2f944bcf232b37a90fce4c2e0",
        "main/models/hub75-frame-coupler-middle/model.sc",
        "e13128f23063ae28d28fd8d3d185a879f891fdf1a6947a979778d0e30e4bb5f5",
        176,
    ),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("fetch", "check"))
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    for name, case in CASES.items():
        folder = args.root / name
        if args.action == "fetch":
            _fetch(folder, case)
        else:
            _check(name, folder, case)


def _fetch(folder, case):
    repo, commit, path, digest, _ = case
    with urlopen(f"https://raw.githubusercontent.com/{repo}/{commit}/{path}", timeout=60) as response:
        data = response.read()
    assert hashlib.sha256(data).hexdigest() == digest
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "model.sc").write_bytes(data)


def _check(name, folder, case):
    from cad_analyzer.adapters.solidcraft import capture
    from cad_analyzer.reporting import report
    from cad_analyzer.reproduction.runner import reproduce

    _, _, _, digest, feature_count = case
    source = folder / "model.sc"
    if name == "middle-coupler-current":
        from check_parametric import qualify
        folder = qualify(source, folder)
        manifest = json.loads((folder / "capture/capture.json").read_text())
        snapshot = json.loads((folder / "report/snapshot.json").read_text())
        reproduction = json.loads((folder / "reproduction/reproduction.json").read_text())
    else:
        manifest = capture(source, folder / "capture")
        snapshot = report(folder / "capture", folder / "report")
        reproduction = reproduce(source, snapshot, folder / "reproduction")
    assert hashlib.sha256(source.read_bytes()).hexdigest() == digest
    assert snapshot["source"]["sha256"] == digest
    assert len(snapshot["features"]) == feature_count
    assert manifest["inspection_runtime_starts"] == 2
    result = json.loads((folder / "report/recognition.json").read_text())
    assert result["source_sha256"] == digest
    for filename in ("report.md", "design-context.md"):
        assert "Repeated design structures" in (folder / "report" / filename).read_text()
    groups = result["groups"]
    if name == "wall-hook":
        assert not groups
    elif name == "center-coupler":
        assert sum(g["kind"] == "CylinderFeature" and len(g["members"]) == 2 for g in groups) >= 3, result
    elif name == "middle-coupler-current":
        assert len(groups) == 6 and all(g["kind"] == "CylinderFeature" for g in groups)
    else:
        for kind in ("CylinderFeature", "ConeFeature"):
            assert any(g["kind"] == kind and len(g["members"]) == 24 for g in groups), result
        runs = [r for g in groups for r in g["regular_runs"]]
        assert sum(abs(r["pitch_mm"] - 10) < 1e-6 for r in runs) >= 5, result
    print("REPRODUCTION_CASE", name, json.dumps(reproduction), flush=True)
    assert reproduction["status"] == "pass", reproduction
    assert reproduction["checks_total"] == reproduction["checks_passed"] == 10
    assert reproduction["source_unchanged"]
    assert reproduction["surface_status"] == "pass"
    assert reproduction["surface_max_mm"] <= 0.05
    surface = json.loads((folder / "reproduction/surface.json").read_text())
    assert surface["source_export"]["source_sha256"] == digest
    assert surface["candidate_export"]["source_sha256"] == reproduction["candidate_sha256"]
    assert all(surface[key]["over_tolerance"] == 0 for key in
               ("source_to_candidate", "candidate_to_source"))
    print("RECOGNITION_CASE", name, json.dumps({
        "groups": [{"kind": g["kind"], "members": len(g["members"]),
                    "runs": g["regular_runs"]} for g in groups],
        "skipped": result["skipped"],
        "inspection_runtime_starts": manifest["inspection_runtime_starts"],
    }), flush=True)


if __name__ == "__main__":
    main()
