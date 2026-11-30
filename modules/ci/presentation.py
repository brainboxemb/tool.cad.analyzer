"""Render and qualify the existing smoke site without invoking CAD again."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    """Run Hugo, content checks, and browser styling checks."""
    os.chdir(ROOT)
    _run("sudo", "chown", "-R", f"{os.getuid()}:{os.getgid()}", "build/site-source")
    _run("hugo", "--source", "build/site-source", "--destination", str(ROOT / "build/site"),
         "--baseURL", "https://brainboxemb.github.io/tool.cad.analyzer/")
    _run(sys.executable, "tests/integration/check_site.py", "build/site")
    _run(sys.executable, "tests/integration/check_wall_hook.py", "build/site/data/wall-hook/model")
    _run(sys.executable, "tests/integration/check_middle_coupler.py", "build/site/data/middle-coupler/model")
    review_source = ROOT / "build/recognition-cases/middle-coupler-current/site-source"
    review_site = ROOT / "build/parameter-review-site"
    _run("sudo", "chown", "-R", f"{os.getuid()}:{os.getgid()}", str(review_source))
    _run("hugo", "--source", str(review_source), "--destination", str(review_site),
         "--baseURL", "https://example.invalid/review/")
    _run(sys.executable, "tests/integration/check_parametric_site.py", str(review_site))
    _run(sys.executable, "-m", "playwright", "install", "--with-deps", "chromium")
    _run(sys.executable, "tests/integration/check_style.py", "build/site", "build/style-screenshots")


def _run(*args):
    subprocess.run(args, check=True)


if __name__ == "__main__":
    main()
