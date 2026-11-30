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
    review = root / "parametric/review.json"
    if review.is_file():
        lines.extend(_render_review(root / "parametric", prefix + "reproduction/parametric/"))
    lines += ["", "## Limits", "",
              "This is deterministic reproduction of supported native history, not recovery of original design intent.",
              "Original constraints and semantic parameter sharing are not automatically recovered."]
    lines += [f"- {cell(item)}" for item in result.get("limitations", [])]
    return "\n".join(lines)


def _render_review(root, prefix):
    """Show independently checked candidate and controlled edits, not inferred intent."""
    review = json.loads((root / "review.json").read_text(encoding="utf-8"))
    lines = ["", "## Parametric review candidate", "",
             f"**Status: {cell(review['status'])}** — {cell(review['stage'])}",
             "", "The independent reproduction above is retained unchanged.",
             "", f"[Review evidence]({prefix}review.json)"]
    if "selection_policy" in review:
        lines += ["", "Automatic selection; no manual feature or diameter settings.",
                  "", f"Policy: {cell(review['selection_policy'])}. "
                  f"Test increase: {review['test_delta_mm']} mm.",
                  "", f"Supported families: {len(review['proposals'])}."]
        if review["proposals"]:
            lines += ["", "| Family | Diameter (mm) | Trial |", "| --- | ---: | --- |"]
            selected = {p["parameter"] for p in review.get("selected_families", [])}
            if not selected and review.get("proposal"):
                selected.add(review["proposal"]["parameter"])
            trials = {t["parameter"]: t["status"] for t in review.get("edit_trials", [])}
            for proposal in review["proposals"]:
                ids = ", ".join(map(str, proposal["feature_ids"]))
                lines.append(f"| {ids} | {proposal['default_mm']} | "
                             f"{trials.get(proposal['parameter'], 'Selected' if proposal['parameter'] in selected else 'Not tested')} |")
    if review.get("reason"):
        lines += ["", cell(review["reason"])]
    if "baseline_fields" in review:
        lines += ["", f"Scalar fields: {review['baseline_fields']} → {review['candidate_fields']}.",
                  "", "Matching native expressions support these proposals; original design intent is not proven."]
    series = review.get("profile_series", [])
    if series:
        lines += ["", "### Progressive profile compaction", "",
                  "Measured affine profile sequences are emitted as ordinary Forge loops. "
                  "The original sketch/extrusion count and operation order are retained."]
        if "baseline_lines" in review:
            lines += ["", f"Source lines: {review['baseline_lines']} → {review['candidate_lines']}."]
        lines += ["", "| Sections | Plane | Offset step (mm) | Extrusion (mm) | Maximum fit residual (mm) |",
                  "| ---: | --- | ---: | ---: | ---: |"]
        for run in series:
            lines.append(f"| {run['count']} | {cell(run['plane'])} | {run['offset_step_mm']:.9g} | "
                         f"{run['distance_mm']:.9g} | {run['maximum_fit_residual_mm']:.6g} |")
        lines += ["", f"Default geometry: **{cell(review.get('profile_default_geometry', 'not verified'))}**. "
                  "Profile dimension/count edits have not been qualified; the measured law is not recovered intent."]
    mirrors = review.get("mirrored_profiles", [])
    if mirrors:
        lines += ["", "### Mirrored profile reuse", "",
                  "A measured seed profile is reused with local coordinate sign transforms. "
                  "Original sketch names, offsets, extrusion distances and feature order are retained.",
                  "", "| Profiles | Plane | Sign transforms | Maximum residual (mm) |",
                  "| ---: | --- | --- | ---: |"]
        for run in mirrors:
            lines.append(f"| {run['count']} | {cell(run['plane'])} | "
                         f"{run['sign_transforms']} | {run['maximum_match_residual_mm']:.6g} |")
        lines += ["", f"Default geometry: **{cell(review.get('profile_default_geometry', 'not verified'))}**. "
                  "Mirrored profile edits have not been qualified."]
    default = review.get("default_reproduction", {})
    if default:
        lines += ["", f"Default geometry: **{cell(default['status'])}**."]
        if "surface_max_mm" in default:
            lines.append(f"Maximum sampled deviation: {default['surface_max_mm']:.6g} mm.")
    edits = review.get("edit_trials")
    if edits is None:
        edits = [dict(review["edit"], path="edit",
                      parameter=review["proposal"]["parameter"])] if "edit" in review else []
    for edit in edits:
        lines += ["", f"### Controlled diameter edit — {edit['parameter']}", "",
                  f"{edit['old_diameter_mm']} → {edit['new_diameter_mm']} mm: **{cell(edit['status'])}**."]
        if edit.get("reason"):
            lines += ["", cell(edit["reason"])]
        if "checks" in edit:
            lines += ["", f"Observed radii: {edit['observed_radii_mm']} mm.",
                      "", f"Volume: {edit['volume_before_mm3']} → {edit['volume_after_mm3']} mm³.",
                      "", "| Check | Result |", "| --- | --- |"]
            for name, passed in edit["checks"].items():
                lines.append(f"| {cell(name.replace('_', ' '))} | {'Pass' if passed else 'Different'} |")
            lines += ["", edit["scope"]]
    for part in ["default", *(edit["path"] for edit in edits)]:
        if (root / part / "preview.png").is_file():
            lines += ["", f"![{part} candidate]({prefix}{part}/preview.png)"]
        for name in ("model.py", "model.sc", "snapshot.json", "comparison.json", "surface.json", "reproduction.json"):
            if (root / part / name).is_file():
                lines.append(f"- [{part}/{name}]({prefix}{part}/{name})")
    if (root / "default/model.py").is_file():
        source = (root / "default/model.py").read_text(encoding="utf-8")
        lines += ["", "### Parametric Forge source", "", "~~~python", source.rstrip(), "~~~", ""]
    return lines
