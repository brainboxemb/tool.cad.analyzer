"""Prepare pinned optional Forge and verification wheels for native CI."""
from pathlib import Path
import subprocess
import sys

import yaml


def build_reproduction_wheels(root: Path, wheels: Path) -> None:
    """Import immutable dependency revisions and build their public packages."""
    externals = root / "build" / "externals"
    externals.mkdir()
    manifest = root / "dependencies.repos"
    with manifest.open("rb") as stream:
        subprocess.run(["vcs", "import", str(externals)], stdin=stream, check=True)
    dependencies = yaml.safe_load(manifest.read_text(encoding="utf-8"))["repositories"]
    for name, subdirectory in (("forge", "cadlib"), ("verification", ".")):
        checkout = externals / name
        actual = subprocess.check_output(
            ["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True
        ).strip()
        if actual != dependencies[name]["version"]:
            raise ValueError(f"Unexpected dependency revision: {name} {actual}")
        subprocess.run(
            [sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir",
             str(wheels), str(checkout / subdirectory)],
            check=True,
        )
