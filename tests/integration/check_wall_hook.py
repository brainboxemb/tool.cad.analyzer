"""Real-design acceptance and diagnostic evidence; no original Forge source."""
import hashlib
import json
from pathlib import Path
import sys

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
