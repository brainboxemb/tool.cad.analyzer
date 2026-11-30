"""Fetch the immutable, native catalog output without consulting Forge source."""
import hashlib
from pathlib import Path
import sys
from urllib.request import urlopen

REPOSITORY = "brainboxemb/2026-011-02.cad.solidcraft"
COMMIT = "0d2c16932366544ad0dfc330647e9e60d170c967"
MODELS = {
    "wall-hook": "72d9961eef9990259af7875d5e43245dcfa8051c",
    "hub75-frame-coupler-middle": "b6d4fecc12856ee974ca2333df6068b58c7dfeb4",
}


def main():
    model = sys.argv[1]
    blob = MODELS[model]
    path = f"main/models/{model}/model.sc"
    target = Path(sys.argv[2])
    with urlopen(f"https://raw.githubusercontent.com/{REPOSITORY}/{COMMIT}/{path}", timeout=60) as response:
        data = response.read()
    actual = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    if actual != blob:
        raise ValueError(f"Native source Git blob mismatch: {actual}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(data)
    print("CATALOG_SOURCE", model, COMMIT, blob, hashlib.sha256(data).hexdigest(), flush=True)


if __name__ == "__main__":
    main()
