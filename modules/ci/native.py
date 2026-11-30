"""Run repository-owned native acceptance and build the smoke site source."""
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from runtime import load_runtime

ROOT = Path(__file__).resolve().parents[2]


def main():
    """Run the existing native tests with the configured immutable runtime."""
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT / "src"))
    from cad_analyzer.adapters.solidcraft import VERSION

    config = load_runtime(ROOT)
    image = config["image"]
    if config["version"] != VERSION:
        raise ValueError(f"Configured engine {config['version']} differs from adapter {VERSION}")
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    build.chmod(0o777)
    _run("docker", "pull", image)
    with (build / "runtime-image.json").open("w", encoding="utf-8") as output:
        subprocess.run(["docker", "image", "inspect", image], stdout=output, check=True)
    _native(image, "python", "modules/ci/probe.py", "--out", "build/probe")
    _python("tests/integration/check_plate.py", "build/probe", "build/report")
    _native(image, "python", "tests/integration/check_patterns.py", "build/patterns")
    _native(image, "python", "tests/integration/check_assembly.py", "build/assembly")
    _python("tests/integration/check_auto.py", "build")
    _python("modules/smoke/fetch_catalog.py", "wall-hook", "build/wall-hook/model.sc")
    _python("modules/smoke/fetch_catalog.py", "hub75-frame-coupler-middle", "build/middle-coupler/model.sc")
    _python("examples/smoke-project/stage.py", "build", "build/smoke-project")
    _native(image, "python", "-m", "cad_analyzer.cli", "build", "build/smoke-project",
            "--out", "build/site-source", "--title", "CAD Analyzer smoke project",
            "--source-ref", os.environ.get("GITHUB_SHA", "local"), "--step-previews", "wall-hook")
    _qualify_wheel(image)


def _qualify_wheel(image):
    _python("tests/integration/check_recognition.py", "fetch", "build/recognition-cases")
    _run("chmod", "-R", "a+rwX", "build/recognition-cases")
    _run(sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir", "build/wheels", ".")
    wheels = list((ROOT / "build/wheels").glob("cad_analyzer-*.whl"))
    if len(wheels) != 1:
        raise ValueError("Expected exactly one analyzer wheel in clean build directory")
    with ZipFile(wheels[0]) as wheel:
        names = wheel.namelist()
        if "cad_analyzer/probe.py" in names or any(name.startswith("modules/") for name in names):
            raise ValueError("Repository-only qualification code leaked into the public wheel")
    _run("docker", "run", "--rm", "--pull=never", "-v", f"{ROOT}:/workspace",
         "-w", "/tmp", image, "python", "/workspace/modules/ci/installed.py",
         f"/workspace/build/wheels/{wheels[0].name}")


def _native(image, *args):
    _run("docker", "run", "--rm", "--pull=never", "-v", f"{ROOT}:/workspace",
         "-w", "/workspace", "-e", "PYTHONPATH=/workspace/src:/workspace", image, *args)


def _python(*args):
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    subprocess.run([sys.executable, *args], env=env, check=True)


def _run(*args):
    subprocess.run(args, check=True)


if __name__ == "__main__":
    main()
