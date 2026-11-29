"""Deterministic Markdown and JSON reports from captured evidence."""
from pathlib import Path

from .adapters.solidcraft import write_json
from .adapters.solidcraft_snapshot import load_snapshot
from .analysis import compare, hints
from .model import read_json
from .patterns import observations
from .assembly import inventory
from .design_context import render_context
from .construction import construction_outline


def cell(value):
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "&#124;").replace("\n", " ").replace("\r", " ")


def render(snapshot, recommendations):
    lines = ["# CAD design analysis", "", f"Source: {cell(snapshot['source']['name'])}",
             f"SHA-256: {snapshot['source']['sha256']}", f"Engine: {cell(snapshot['source']['version'])}",
             "", "## Feature history", "", "| ID | Name | Type | Operation | State | Definition |", "| --- | --- | --- | --- | --- | --- |"]
    for item in snapshot["features"]:
        row, detail = item["summary"], item["detail"]
        state = "suppressed" if row.get("suppressed") else "rolled back" if row.get("rolled_back") else "active"
        operation = detail["definition"].get("operation", "—") if detail else "unknown"
        lines.append("| " + " | ".join(map(cell, [row["id"], row["name"], row["type"], operation, state, "captured" if detail else "not requested"])) + " |")
    lines += [""] + construction_outline(snapshot)
    lines += ["", "## Parameters", "", "| Name | Expression | Value | Unit | Uses |", "| --- | --- | --- | --- | --- |"]
    for p in snapshot["parameters"]:
        lines.append("| " + " | ".join(map(cell, [p["name"], p.get("expression"), p.get("value"), p.get("unit"), ", ".join(p.get("uses", []))])) + " |")
    lines += ["", "## Bodies", "", "| Name | Volume (mm³) | Faces |", "| --- | --- | --- |"]
    for b in snapshot["bodies"]:
        lines.append("| " + " | ".join(map(cell, [b["name"], b.get("volume_mm3", "unknown"), b.get("faces", "unknown")])) + " |")
    lines += ["", "## Sketches", "", "| ID | Name | DOF | Status |", "| --- | --- | --- | --- |"]
    for s in snapshot["sketches"]:
        row = s["summary"]
        lines.append("| " + " | ".join(map(cell, [row["id"], row["name"], row.get("dof", "unknown"), row.get("status", "unknown")])) + " |")
    assembly = inventory(snapshot)
    lines += ["", "## Component definitions", "", "| ID | Name | Owned bodies |", "| --- | --- | --- |"]
    for c in assembly["definitions"]:
        lines.append("| " + " | ".join(map(cell, [c["id"], c["name"], ", ".join(c["bodies"])])) + " |")
    lines += ["", "## Occurrence paths", "", "| Path (IDs) | Component ID | Name | World origin (mm) |", "| --- | --- | --- | --- |"]
    for p in assembly["world_paths"]:
        origin = [round(row[3], 8) for row in p["world_matrix"][:3]]
        lines.append("| " + " | ".join(map(cell, ["/".join(map(str, p["path"])), p["component"], p["name"], origin])) + " |")
    lines += ["", "World transforms are derived by composing the native local placement matrices; see assembly.json."]
    lines += ["", "## Native pattern evidence", ""]
    found = observations(snapshot)
    for row in found:
        lines.append(f"- {cell(row['kind'])}: {cell(row['name'])} (response indexes {row['evidence']})")
    if not found:
        lines.append("No recognized native pattern evidence in the captured scope.")
    lines += ["", "## Modeling hints", ""]
    for hint in recommendations:
        lines.append(f"- **{cell(hint['entity']['name'])}:** {cell(hint['message'])} (response indexes {hint['evidence']})")
    if not recommendations:
        lines.append("No hints from the currently implemented rules.")
    lines += ["", "## Scope", "", "Raw evidence is in the capture response files. Response indexes are zero-based global indexes; snapshot.json coverage.evidence_files maps each index to its file and local index. Feature details not requested are unknown. This report does not reconstruct user actions or verify geometric equivalence.", ""]
    return "\n".join(lines)


def report(capture_dir: Path, out: Path):
    snapshot = load_snapshot(capture_dir)
    recommendations = hints(snapshot)
    out.mkdir(parents=True, exist_ok=False)
    write_json(out / "snapshot.json", snapshot)
    write_json(out / "hints.json", recommendations)
    write_json(out / "patterns.json", observations(snapshot))
    write_json(out / "assembly.json", inventory(snapshot))
    (out / "report.md").write_text(render(snapshot, recommendations), encoding="utf-8")
    (out / "design-context.md").write_text(render_context(snapshot, recommendations), encoding="utf-8")
    return snapshot


def trajectory(root: Path, out: Path):
    rows = read_json(root / "revisions.json")
    if not rows:
        raise ValueError("Empty trajectory")
    out.mkdir(parents=True, exist_ok=False)
    previous = None
    parent = None
    history = []
    for row in rows:
        name = row["revision"]
        if not name or Path(name).name != name or name in (".", "..") or row["parent"] != parent:
            raise ValueError("Invalid checkpoint lineage")
        if row["capture"] != f"{name}/capture/capture.json":
            raise ValueError("Unexpected capture path")
        target = out / name
        snapshot = report(root / name / "capture", target)
        if snapshot["source"]["sha256"] != row["source_sha256"]:
            raise ValueError("Checkpoint source hash mismatch")
        if previous is not None:
            delta = compare(previous, snapshot)
            write_json(target / "diff.json", delta)
            history.append((parent, name, delta))
        previous, parent = snapshot, name
    lines = ["# Incremental design analysis", "", "Comparison follows explicitly declared checkpoint lineage, not document session IDs.", ""]
    for parent, name, delta in history:
        lines += [f"## {cell(parent)} → {cell(name)}", "", f"[Design report]({name}/report.md) · [Full diff]({name}/diff.json)", ""]
        f = delta["features"]
        lines.append(f"- Features added: {cell(f['added'])}; removed: {cell(f['removed'])}")
        for item in f["modified"]:
            for key, values in item["fields"].items():
                lines.append(f"- Feature {item['identity']} — {cell(key)}: {cell(values['before'])} → {cell(values['after'])}")
        for item in delta["parameters"]["modified"]:
            if "value" in item["fields"]:
                v = item["fields"]["value"]
                lines.append(f"- Parameter {cell(item['identity'])}: {cell(v['before'])} → {cell(v['after'])}")
        for item in delta["bodies"]["measurement_changes"]:
            v = item["fields"].get("volume_mm3")
            if v:
                lines.append(f"- Body {cell(item['name'])} volume: {v['before']:.6g} → {v['after']:.6g} mm³")
        for section in ("definitions", "placements", "world_paths"):
            group = delta["assembly"][section]
            if group["added"] or group["removed"] or group["modified"]:
                lines.append(f"- Assembly {section}: {len(group['added'])} added, {len(group['removed'])} removed, {len(group['modified'])} modified.")
        lines.append("")
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
