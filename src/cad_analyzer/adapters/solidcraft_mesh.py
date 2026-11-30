"""Read-only native STL export for independent geometric verification."""
import json
from pathlib import Path

from .solidcraft import command, run_cli, sha256, write_json


def export_stl(native: Path, mesh: Path, evidence: Path, *, chord_mm: float, cli: str) -> dict:
    """Export fixed world coordinates without changing the saved native model."""
    before = sha256(native)
    evidence.mkdir(parents=True, exist_ok=False)
    request = evidence / "request.json"
    response = evidence / "response.json"
    write_json(request, {"commands": [command(
        "file.export", path=str(mesh.resolve()), format="stl",
        chord=chord_mm, lay_on_print_faces=False,
    )]})
    try:
        result = run_cli(cli, [
            "run", str(request), "--in", str(native), "--param-check", "strict",
            "--results", "--json-out", str(response), "--quiet",
        ], timeout=240)
        (evidence / "stdout.txt").write_text(result.stdout, encoding="utf-8")
        (evidence / "stderr.txt").write_text(result.stderr, encoding="utf-8")
        rows = json.loads(response.read_text(encoding="utf-8"))
        if (not isinstance(rows, list) or len(rows) != 1
                or not isinstance(rows[0], dict) or rows[0].get("skipped")
                or rows[0].get("error")):
            raise ValueError("Incomplete STL export")
        if not mesh.is_file() or mesh.stat().st_size <= 84:
            raise ValueError("Missing or empty STL")
        manifest = {
            "source_sha256": before,
            "mesh_sha256": sha256(mesh),
            "mesh_bytes": mesh.stat().st_size,
            "chord_mm": chord_mm,
            "response": rows[0],
        }
        write_json(evidence / "export.json", manifest)
        return manifest
    finally:
        if sha256(native) != before:
            raise RuntimeError("Native source changed during STL export")
