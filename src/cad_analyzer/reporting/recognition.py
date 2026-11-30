"""Render repeated-structure observations for human review."""

def summary_lines(result):
    """Compact human/AI-facing interpretation, with IDs for native lookup."""
    lines = ["## Repeated design structures", "",
             "Observed geometric similarities are candidates for shared parameters or patterns, not recovered design intent.", ""]
    if not result["groups"]:
        lines += ["No repeated families recognized in the captured scope.", ""]
    for group in result["groups"]:
        ids = ", ".join(str(m["feature_id"]) for m in group["members"])
        lines.append(f"- {group['kind']}: {len(group['members'])} similar operations (feature IDs: {ids}).")
        for run in group["regular_runs"]:
            lines.append(f"  - {run['count']} placements along {run['axis']} at {run['pitch_mm']:.6g} mm; "
                         "review history and target API before replacing with a pattern.")
        for candidate in group["shared_value_candidates"]:
            lines.append(f"  - Shared-value candidate: {candidate['label']} = {candidate['value']:.6g} "
                         f"{candidate['unit']} ({len(candidate['parameter_ids'])} parameter IDs).")
    lines += ["", f"Skipped eligible operations: {len(result['skipped'])}.",
              result["note"], ""]
    return lines
