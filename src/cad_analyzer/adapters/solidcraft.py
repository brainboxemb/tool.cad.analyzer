"""Version-pinned, read-only SolidCraft capture of saved native designs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

from ..model import indexed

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


def _batch(model, out, cli, requests, *, stem=""):
    request_file = out / (stem + "requests.json")
    result_file = out / (stem + "responses.json")
    write_json(request_file, {"commands": requests})
    result = run_cli(cli, ["run", str(request_file), "--in", str(model),
                           "--param-check", "strict", "--results", "--json-out",
                           str(result_file), "--quiet"])
    (out / (stem + "stdout.txt")).write_text(result.stdout, encoding="utf-8")
    (out / (stem + "stderr.txt")).write_text(result.stderr, encoding="utf-8")
    raw = json.loads(result_file.read_text(encoding="utf-8"))
    if not isinstance(raw, list) or len(raw) != len(requests) or not all(isinstance(row, dict) for row in raw):
        raise ValueError("Native request/response count or shape mismatch")
    return raw, {"requests": request_file.name, "responses": result_file.name,
                 "request_count": len(requests)}


def discover_details(document):
    """Use numeric native IDs, not possibly ambiguous display names."""
    features = indexed(document["timeline"], "id")
    sketches = indexed(document["sketches"], "id")
    if not sketches.keys() <= features.keys():
        raise ValueError("Sketch inventory is not a subset of the timeline")
    if any(type(i) is not int or i < 0 for i in features):
        raise ValueError("Invalid native feature identity")
    return ([command("timeline.inspect", feature=i) for i in features]
            + [command("sketch.inspect", sketch=i) for i in sketches])


def capture(model: Path, out: Path, *, cli="solidcraft-cli", features=None, sketches=None) -> dict:
    """Capture all details by default; explicit selectors request a bounded subset.

    Automatic capture uses at most two engine starts, independently of feature
    count. Raw response arrays remain untouched, and their sessions are distinct.
    """
    model = model.resolve(strict=True)
    if not model.is_file() or model.suffix.lower() != ".sc":
        raise ValueError("Expected an existing .sc design")
    out = out.resolve()
    version = check_version(cli)
    before = sha256(model)
    out.mkdir(parents=True, exist_ok=False)
    automatic = features is None and sketches is None
    requests = inspection_requests(features or (), sketches or ())
    start = time.monotonic()
    try:
        raw, batch = _batch(model, out, cli, requests)
        batches = [batch]
        if sha256(model) != before:
            raise RuntimeError("Source file changed during capture")
        if automatic:
            details = discover_details(raw[1])
            if details:
                # The second session is a fresh load of the same saved bytes.
                detail_raw, detail_batch = _batch(model, out, cli, details, stem="detail-")
                for request, response in zip(details, detail_raw):
                    key = "feature" if request["command"] == "timeline.inspect" else "sketch"
                    if response.get("id") != request["params"][key]:
                        raise ValueError("Detail response identity mismatch")
                batches.append(detail_batch)
        if sha256(model) != before:
            raise RuntimeError("Source file changed during capture")
        manifest = {"schema": "capture/2", "engine": "solidcraft", "version": version,
                    "source_name": model.name, "source_sha256": before,
                    "source_unchanged": True, "scope": "automatic" if automatic else "selected",
                    "request_count": sum(b["request_count"] for b in batches),
                    "inspection_runtime_starts": len(batches), "version_checks": 1,
                    "elapsed_seconds": round(time.monotonic() - start, 6),
                    "batches": batches}
        write_json(out / "capture.json", manifest)
        return manifest
    except Exception as exc:
        write_json(out / "failure.json", {"error": str(exc), "source_sha256": before})
        raise
