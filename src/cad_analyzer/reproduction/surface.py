"""Consumer-owned surface screening policy using the CAD verification library."""
from pathlib import Path
from tempfile import TemporaryDirectory

from ..adapters.solidcraft import write_json
from ..adapters.solidcraft_mesh import export_stl

CHORD_MM = 0.02
TOLERANCE_MM = 0.05
AREA_SAMPLES = 4096
CENTROID_SAMPLES = 4096
SEED = 20261129
BATCH_SIZE = 16


def verify_surfaces(native: Path, rebuilt: Path, out: Path, *, cli: str) -> dict:
    """Retain export evidence and both directional metrics, not duplicate STL assets."""
    from cad_verification import VerificationFailure, compare_mesh_surfaces

    with TemporaryDirectory(prefix="cad-surface-") as directory:
        source = Path(directory) / "source.stl"
        candidate = Path(directory) / "candidate.stl"
        source_export = export_stl(native, source, out / "source-export",
                                   chord_mm=CHORD_MM, cli=cli)
        candidate_export = export_stl(rebuilt, candidate, out / "candidate-export",
                                      chord_mm=CHORD_MM, cli=cli)
        try:
            result = compare_mesh_surfaces(
                source, candidate, tolerance_mm=TOLERANCE_MM,
                area_samples=AREA_SAMPLES, centroid_samples=CENTROID_SAMPLES,
                seed=SEED, batch_size=BATCH_SIZE,
            )
        except VerificationFailure as exc:
            result = exc.evidence
        result.update(chord_mm=CHORD_MM, source_export=source_export,
                      candidate_export=candidate_export)
        write_json(out / "surface.json", result)
        return result
