"""Fetch the immutable, native catalog output without consulting Forge source."""
import hashlib
from pathlib import Path
import sys
from urllib.request import urlopen

REPOSITORY = "brainboxemb/2026-011-02.cad.solidcraft"
COMMIT = "0d2c16932366544ad0dfc330647e9e60d170c967"
PATH = "main/models/wall-hook/model.sc"
BLOB = "72d9961eef9990259af7875d5e43245dcfa8051c"
target = Path(sys.argv[1])
with urlopen(f"https://raw.githubusercontent.com/{REPOSITORY}/{COMMIT}/{PATH}", timeout=60) as response:
    data = response.read()
actual = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
if actual != BLOB:
    raise ValueError(f"Native source Git blob mismatch: {actual}")
target.parent.mkdir(parents=True, exist_ok=True)
with target.open("xb") as stream:
    stream.write(data)
print("WALL_HOOK_SOURCE", COMMIT, BLOB, hashlib.sha256(data).hexdigest(), flush=True)
