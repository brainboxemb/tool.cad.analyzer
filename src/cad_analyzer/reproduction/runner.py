"""Generate, compile and replay a deterministic Forge candidate from one snapshot."""
from importlib.metadata import version
from pathlib import Path

from ..adapters.solidcraft import capture, sha256, write_json
from ..adapters.solidcraft_previews import preview
from ..adapters.solidcraft_snapshot import load_snapshot
from ..analysis.recognition import analyze
from .comparison import compare
from .converter import Unsupported, translate
from .surface import verify_surfaces
from .parametric import generate_combined_candidate, propose_sharing
from .profile_series import compact_profiles, compact_mirrors


def reproduce(native: Path, snapshot: dict, out: Path, *, cli="solidcraft-cli",
              shared_diameter_features=(), shared_diameter_proposals=(),
              compact_profile_series=False) -> dict:
    """Preserve the source and record explicit reproduction status and evidence.

    Forge and the verification library are optional installed dependencies.
    Only deterministic source emitted by the converter is executed. Explicit
    feature IDs or internally recognized proposals select a review candidate;
    the default independent-field reproduction remains unchanged.
    """
    digest = snapshot["source"]["sha256"]
    if sha256(native) != digest:
        raise ValueError("Reproduction input differs from captured snapshot")
    out.mkdir(parents=True, exist_ok=False)
    result = {
        "schema": "forge-reproduction/1",
        "source_sha256": digest,
        "status": "blocked",
        "stage": "translation",
        "scope": "Native measurement/history and sampled surface screening, not exact BREP equivalence",
    }
    try:
        source, mapping = translate(snapshot)
        if shared_diameter_features and shared_diameter_proposals:
            raise ValueError("Choose only one internal candidate selection route")
        if shared_diameter_features:
            proposals = propose_sharing(snapshot, analyze(snapshot), mapping)
            selected = sorted(shared_diameter_features)
            shared_diameter_proposals = [p for p in proposals if p["feature_ids"] == selected]
            if len(shared_diameter_proposals) != 1:
                raise Unsupported("Selected features do not form a supported sharing proposal")
        if shared_diameter_proposals:
            families = list(shared_diameter_proposals)
            source = generate_combined_candidate(source, families)
            mapping["selected_sharing"] = families[0]
            mapping["selected_families"] = families
            result["shared_diameter"] = families[0]
            result["selected_families"] = families
            result["edit_qualification"] = "not_tested"
            result["scope"] += "; selected parameter sharing requires edit qualification"
        if compact_profile_series:
            source, series = compact_profiles(source, snapshot, mapping)
            source, mirrors = compact_mirrors(source, snapshot, mapping)
            mapping["mirrored_profiles"] = mirrors
            result["mirrored_profiles"] = mirrors
            mapping["profile_series"] = series
            result["profile_series"] = series
            result["scope"] += "; measured profile compaction, default geometry only"
        model = out / "model.py"
        model.write_text(source, encoding="utf-8")
        write_json(out / "mapping.json", mapping)
        result["limitations"] = mapping["limitations"]
        result["stage"] = "compile"
        from scpf import run_script
        from scpf.headless import run_document

        result["forge_version"] = version("scpf")
        result["verification_version"] = version("brainboxemb-cad-verification-lib")
        compiled = run_script(model)
        write_json(out / "compiled.json", compiled)
        result["stage"] = "replay"
        rebuilt = out / "model.sc"
        run_document(compiled, save=rebuilt, results_out=out / "results.json",
                     replay_log_out=out / "replay-log.json", executable=cli)
        result["stage"] = "verification"
        manifest = capture(rebuilt, out / "capture", cli=cli)
        candidate = load_snapshot(out / "capture")
        write_json(out / "snapshot.json", candidate)
        preview(rebuilt, out / "preview.png", cli)
        comparison = compare(snapshot, candidate)
        write_json(out / "comparison.json", comparison)
        result.update(measurement_status=comparison["status"],
                      candidate_sha256=manifest["source_sha256"],
                      checks_passed=sum(check["pass"] for check in comparison["checks"]),
                      checks_total=len(comparison["checks"]))
        result["stage"] = "surface-verification"
        surface = verify_surfaces(native, rebuilt, out, cli=cli)
        result.update(surface_status=surface["status"],
                      surface_max_mm=max(surface[key]["max_mm"] for key in
                                         ("source_to_candidate", "candidate_to_source")),
                      surface_tolerance_mm=surface["tolerance_mm"],
                      status="pass" if comparison["status"] == surface["status"] == "pass"
                      else "different", stage="complete")
    except Unsupported as exc:
        result.update(status="unsupported", reason=str(exc))
    except Exception as exc:
        result.update(status="blocked", reason=f"{type(exc).__name__}: {exc}")
    if sha256(native) != digest:
        raise RuntimeError("Source changed during Forge reproduction")
    result["source_unchanged"] = True
    write_json(out / "reproduction.json", result)
    return result
