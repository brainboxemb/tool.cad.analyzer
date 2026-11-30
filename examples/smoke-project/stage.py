"""Stage native test outputs as a consumer-owned .sc-only smoke project."""
from pathlib import Path
import shutil
import sys


def main():
    build, out = map(Path, sys.argv[1:])
    out.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(Path(__file__).with_name("README.md"), out / "README.md")

    for root, owner in (("probe", "plate"), ("assembly/probe", "nested-assembly")):
        for source in sorted((build / root).glob("*/model.sc")):
            _copy(build, out, source.relative_to(build), f"{owner}/revisions/{source.parent.name}.sc")
    for source, owner in (("individual", "separate-cuts"), ("feature-pattern", "feature-pattern"),
                          ("sketch-pattern", "sketch-pattern")):
        _copy(build, out, f"patterns/{source}/001-design/model.sc", f"{owner}/model.sc")

    _copy(build, out, "wall-hook/model.sc", "wall-hook/model.sc")

    _copy(build, out, "middle-coupler/model.sc", "middle-coupler/model.sc")


def _copy(build, out, src, dest):
    dest = out / "analysis" / dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(build / src, dest)


if __name__ == "__main__":
    main()
