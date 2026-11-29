"""Version-pinned, read-only SolidCraft capture of saved native designs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

VERSION = "0.50.0"


def command(name: str, **params) -> dict:
    return {"command": name, "params": params}


def inspection_requests(features=(), sketches=()) -> list[dict]:
    """Build only fixed read-only queries; user names are data, never commands."""
    return [
        command("document.revision"),
        command("document.inspect", measure=True, sketch_counts=True, timeline="summary"),
        command("parameters.list"),
        command("component.list"),
        *[command("timeline.inspect", feature=name) for name in features],
        *[command("sketch.inspect", sketch=name) for name in sketches],
    ]


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else _stream_hash(stream)


def _stream_hash(stream) -> str:
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


def run_cli(cli: str, args: list[str], *, timeout: int = 120) -> subprocess.CompletedProcess:
    try:
        return subprocess.run([cli, *args], capture_output=True, text=True, timeout=timeout, check=True)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            f"Native command failed ({exc.returncode}): {exc.cmd}\n"
            f"stdout: {exc.stdout}\nstderr: {exc.stderr}"
        ) from exc


def check_version(cli: str) -> str:
    result = run_cli(cli, ["--version"], timeout=15)
    value = (result.stdout + " " + result.stderr).strip()
    if not re.search(r"(?<![\w.])" + re.escape(VERSION) + r"(?![\w.\-+])", value):
        raise ValueError(f"Expected SolidCraft {VERSION}; got {value!r}")
    return value


def capture(model: Path, out: Path, *, cli="solidcraft-cli", features=(), sketches=()) -> dict:
    """One native inspection batch; keep evidence verbatim and fail closed."""
    model = model.resolve(strict=True)
    if not model.is_file() or model.suffix.lower() != ".sc":
        raise ValueError("Expected an existing .sc design")
    out = out.resolve()
    version = check_version(cli)
    before = sha256(model)
    out.mkdir(parents=True, exist_ok=False)
    requests = inspection_requests(features, sketches)
    request_file = out / "requests.json"
    result_file = out / "responses.json"
    write_json(request_file, {"commands": requests})
    start = time.monotonic()
    try:
        result = run_cli(cli, ["run", str(request_file), "--in", str(model),
                               "--param-check", "strict", "--results", "--json-out",
                               str(result_file), "--quiet"])
        (out / "stdout.txt").write_text(result.stdout, encoding="utf-8")
        (out / "stderr.txt").write_text(result.stderr, encoding="utf-8")
        raw = json.loads(result_file.read_text(encoding="utf-8"))
        if not isinstance(raw, (list, dict)):
            raise ValueError("Unexpected native results envelope")
        after = sha256(model)
        if before != after:
            raise RuntimeError("Source file changed during capture")
        manifest = {"schema": "capture/1", "engine": "solidcraft", "version": version,
                    "source_name": model.name, "source_sha256": before,
                    "source_unchanged": True, "request_count": len(requests),
                    "inspection_runtime_starts": 1, "version_checks": 1,
                    "elapsed_seconds": round(time.monotonic() - start, 6),
                    "requests": request_file.name, "responses": result_file.name}
        write_json(out / "capture.json", manifest)
        return manifest
    except Exception as exc:
        # Keep failed evidence distinct from a successful capture.
        write_json(out / "failure.json", {"error": str(exc), "source_sha256": before})
        raise
