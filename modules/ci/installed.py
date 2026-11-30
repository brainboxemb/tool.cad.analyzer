"""Qualify installed packages outside the source tree in the native container."""
import os
from pathlib import Path
import subprocess
import sys


def main():
    """Install pinned wheels, qualify original cases, and build the smoke site."""
    target = "/tmp/analyzer"
    wheels = sorted(Path("/workspace/build/wheels").glob("*.whl"))
    subprocess.run([sys.executable, "-m", "pip", "install", "--target", target,
                    *map(str, wheels)], check=True)
    env = dict(os.environ, PYTHONPATH=target)
    subprocess.run([sys.executable, "/workspace/tests/integration/check_recognition.py",
                    "check", "/workspace/build/recognition-cases"], env=env, check=True)
    subprocess.run([sys.executable, "/workspace/tests/integration/check_generalization.py",
                    "/workspace/build/generalization-cases"],
                   env=dict(env, PYTHONPATH=target + os.pathsep + "/workspace"), check=True)
    subprocess.run([sys.executable, "-m", "cad_analyzer.cli", "build",
                    "/workspace/build/smoke-project", "--out", "/workspace/build/site-source",
                    "--title", "CAD Analyzer smoke project", "--source-ref",
                    os.environ.get("GITHUB_SHA", "local"), "--step-previews", "wall-hook",
                    "--forge-reproduction", "wall-hook"], env=env, check=True)


if __name__ == "__main__":
    main()
