"""Present reproduction evidence without invoking Forge or the native engine."""
import json

from ..reporting.construction import cell


def render_reproduction(folder, prefix, result):
    """Render the actual candidate, comparison, and downloadable evidence."""
    root = folder / "reproduction"
    lines = [
        f"**Status: {cell(result['status'])}** — {cell(result['stage'])}",
        "",
        result["scope"],
        "",
    ]
    if result.get("reason"):
        lines += [f"Reason: {cell(result['reason'])}", ""]
    if (root / "preview.png").is_file():
        lines += [
            "| Original | Reconstructed |",
            "| --- | --- |",
            f"| ![Original]({prefix}preview.png) | ![Reconstructed]({prefix}reproduction/preview.png) |",
            "",
            "Native previews are independently framed; the images are not the verification.",
            "",
        ]
    for name in ("model.py", "model.sc", "compiled.json", "mapping.json", "replay-log.json",
                 "results.json", "snapshot.json", "comparison.json", "surface.json", "reproduction.json"):
        if (root / name).is_file():
            lines.append(f"- [{name}]({prefix}reproduction/{name})")
    if (root / "comparison.json").is_file():
        comparison = json.loads((root / "comparison.json").read_text(encoding="utf-8"))
        lines += ["", "## Native measurement and history checks", "",
                  "| Check | Result |", "| --- | --- |"]
        for check in comparison["checks"]:
            status = "Pass" if check["pass"] else "Different"
            lines.append(f"| {cell(check['label'])} | {status} |")
    if (root / "surface.json").is_file():
        surface = json.loads((root / "surface.json").read_text(encoding="utf-8"))
        lines += ["", "## Independent sampled surface verification", "",
                  f"Status: **{surface['status']}**. "
                  f"Tolerance: {surface['tolerance_mm']:.6g} mm; "
                  f"STL chord: {surface['chord_mm']:.6g} mm.", "",
                  "| Direction | Maximum (mm) | P95 (mm) | RMS (mm) | Samples | Over tolerance |",
                  "| --- | ---: | ---: | ---: | ---: | ---: |"]
        for title, key in (("Original → reconstructed", "source_to_candidate"),
                           ("Reconstructed → original", "candidate_to_source")):
            row = surface[key]
            lines.append(f"| {title} | {row['max_mm']:.6g} | {row['p95_mm']:.6g} | "
                         f"{row['rms_mm']:.6g} | {row['samples']} | {row['over_tolerance']} |")
        lines += ["", "Fixed world coordinates; no alignment, scaling or repair. "
                  "Mesh topology is separate evidence. Finite sampling is not exact BREP equality.", ""]
    if (root / "model.py").is_file():
        source = (root / "model.py").read_text(encoding="utf-8")
        lines += ["", "## Generated Forge model", "", "~~~python", source.rstrip(), "~~~", ""]
    lines += ["", "## Limits", "",
              "This is deterministic reproduction of supported native history, not recovery of original design intent.",
              "Original constraints and semantic parameter sharing are not automatically recovered."]
    lines += [f"- {cell(item)}" for item in result.get("limitations", [])]
    return "\n".join(lines)
