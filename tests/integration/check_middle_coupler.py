"""Qualify the real middle coupler using only the captured native model."""
import hashlib
import json
from pathlib import Path
import re
import sys


def main():
    root = Path(sys.argv[1])
    data = (root / "model.sc").read_bytes()
    assert hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == "b6d4fecc12856ee974ca2333df6068b58c7dfeb4"
    snap = json.loads((root / "report/snapshot.json").read_text())
    assert snap["source"]["sha256"] == hashlib.sha256(data).hexdigest()
    assert snap["coverage"]["scope"] == "automatic"
    assert snap["features"] and snap["sketches"] and snap["bodies"]
    assert all(x["detail"] is not None for x in snap["features"] + snap["sketches"])
    context = (root / "report/design-context.md").read_text()
    blocks = [json.loads(b) for b in re.findall(r"~~~json\n(.*?)\n~~~", context, re.S)]
    assert all(x["detail"] in blocks for x in snap["features"])
    for item in snap["sketches"]:
        for field in ("points", "curves", "constraints", "profiles"):
            if field in item["detail"]:
                assert item["detail"][field] in blocks
    assert snap["parameters"] in blocks and snap["bodies"] in blocks
    print("MIDDLE_COUPLER", len(snap["features"]), "timeline entries", len(snap["sketches"]), "sketches", len(snap["parameters"]), "parameters", len(snap["bodies"]), "bodies")
    for b in snap["bodies"]:
        print("BODY", json.dumps(b))
    print("CONTEXT_BYTES", len(context.encode()), "SVG_COUNT", len(list((root / "report/sketches").glob("*.svg"))))


if __name__ == "__main__":
    main()
