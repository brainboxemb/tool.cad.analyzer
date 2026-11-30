"""Real-design acceptance and diagnostic evidence; no original Forge source."""
import hashlib
import json
from pathlib import Path
import re
import sys


def main():
    root = Path(sys.argv[1])
    data = (root / "model.sc").read_bytes()
    assert hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == "72d9961eef9990259af7875d5e43245dcfa8051c"
    snapshot = json.loads((root / "report/snapshot.json").read_text())
    assert snapshot["source"]["sha256"] == hashlib.sha256(data).hexdigest()
    assert snapshot["coverage"]["scope"] == "automatic"
    assert all(f["detail"] is not None for f in snapshot["features"])
    assert all(s["detail"] is not None for s in snapshot["sketches"])
    assert snapshot["bodies"]
    print("WALL_HOOK_NATIVE", len(snapshot["features"]), "features", len(snapshot["sketches"]), "sketches", len(snapshot["parameters"]), "parameters")
    for f in snapshot["features"]:
        d = f["detail"]
        print("FEATURE", d["id"], d["name"], d["type"], json.dumps(d.get("definition"), ensure_ascii=False))
    for b in snapshot["bodies"]:
        print("BODY", json.dumps(b, ensure_ascii=False))
    for s in snapshot["sketches"]:
        d = s["detail"]
        print("SKETCH", d["id"], d["name"], "DOF", d.get("dof"), "status", d.get("status"), "curves", len(d.get("curves", [])))
    print("HINTS", (root / "report/hints.json").read_text())

    # Concrete reconstruction content, not merely a feature count.
    context = (root / "report/design-context.md").read_text()
    blocks = [json.loads(b) for b in re.findall(r"~~~json\n(.*?)\n~~~", context, re.S)]
    for item in snapshot["features"]:
        assert item["detail"] in blocks
    for item in snapshot["sketches"]:
        for key in ("points", "curves", "constraints", "profiles"):
            assert item["detail"][key] in blocks
        assert any(isinstance(b, dict) and b.get("world_plane") == item["detail"]["world_plane"] for b in blocks)
    assert snapshot["parameters"] in blocks
    assert snapshot["bodies"] in blocks
    assert snapshot["components"] in blocks
    print("WALL_HOOK_CONTEXT", len(context.encode()), "bytes", len(blocks), "JSON blocks; exact native reconstruction fields retained")

    outline = (root / "report/report.md").read_text()
    assert "| 4 | 3 | sketch |" in outline and "| 7 | 6 | sketch |" in outline
    assert "48 selectors" in outline
    assert "Step-by-step construction" in outline
    assert "World (X,Y,Z)" in outline and "Local (u,v)" in outline
    for sketch_id in (3,6):
        svg = (root / f"report/sketches/sketch-{sketch_id}.svg").read_text()
        assert "X/Z plane view" in svg and "<line " in svg
        assert f"sketches/sketch-{sketch_id}.svg" in outline
    assert "32 × 15 × 57" in outline
    print("WALL_HOOK_OUTLINE explicit sketch references, selector counts and local geometry verified")

    steps = json.loads((root / "steps/manifest.json").read_text())
    assert steps["source_unchanged"] is True and steps["source_sha256"] == snapshot["source"]["sha256"]
    assert len(steps["steps"]) == len(snapshot["features"])
    assert [s["feature_id"] for s in steps["steps"]] == [x["summary"]["id"] for x in snapshot["features"]]
    assert steps["steps"][0]["bodies"] == 0
    assert all(s["marker"] == s["step"] for s in steps["steps"])
    assert all(s["image"] for s in steps["steps"] if s["bodies"])
    assert len({s["image_sha256"] for s in steps["steps"] if s["bodies"]}) >= 5
    assert abs(steps["steps"][-1]["body_volumes_mm3"][0] - snapshot["bodies"][0]["volume_mm3"]) < 1e-6
    for s in steps["steps"]:
        if s["image"]:
            assert (root / "steps" / s["image"]).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert not list((root / "steps").rglob("*.sc"))
    print("WALL_HOOK_STEP_PREVIEWS", len(steps["steps"]), "steps", sum(bool(s["image"]) for s in steps["steps"]), "native images")


if __name__ == "__main__":
    main()
