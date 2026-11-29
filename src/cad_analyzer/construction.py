"""Readable, deliberately non-inferential construction outline from native records."""
import json


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def cell(value):
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "&#124;").replace("\n", " ").replace("\r", " ")


def definition_summary(definition):
    """Retain unknown fields; shorten only long selection arrays in the outline."""
    parts = []
    for key, value in definition.items():
        if key in ("edges", "faces") and isinstance(value, list):
            parts.append(f"{key}: {len(value)} selectors (exact values in context)")
        elif isinstance(value, dict):
            parts.append(f"{key}: " + ", ".join(f"{k}={compact(v)}" for k, v in value.items()))
        else:
            parts.append(f"{key}: {compact(value)}")
    return "; ".join(parts) or "No definition fields"


def construction_outline(snapshot):
    lines = ["## Construction outline", "",
             "Read in native timeline order. The following is a compact view, not executable code. "
             "All exact selectors and full native records are in the design context.", "",
             "| Step | Feature | State | Definition |", "| ---: | --- | --- | --- |"]
    for i, item in enumerate(snapshot["features"], 1):
        row, d = item["summary"], item["detail"]
        state = "suppressed" if row.get("suppressed") or (d or {}).get("suppressed") else "rolled back" if row.get("rolled_back") or (d or {}).get("rolled_back") else "active"
        summary = definition_summary(d["definition"]) if d and isinstance(d.get("definition"), dict) else "Definition not captured"
        lines.append("| " + " | ".join(map(cell, [i, f"{row['id']} — {row.get('name', '')} ({row.get('type', '')})", state, summary])) + " |")
    lines.extend(["", "## Explicit construction references", "",
                  "Only typed sketch and pattern references are listed here. Body names, timeline adjacency and equal values do not prove feature dependencies.", "",
                  "| Consumer feature | Referenced feature | Native field |", "| ---: | ---: | --- |"])
    ids = {x["summary"]["id"] for x in snapshot["features"]}
    found = False
    for item in snapshot["features"]:
        d = item["detail"]
        if not d or not isinstance(d.get("definition"), dict):
            continue
        definition = d["definition"]
        refs = []
        if d.get("type") == "extrude" and type(definition.get("sketch")) is int:
            refs.append(("sketch", definition["sketch"]))
        if d.get("type") == "pattern" and isinstance(definition.get("features"), list):
            refs.extend(("features", ref) for ref in definition["features"] if type(ref) is int)
        for field, ref in refs:
            found = True
            target = str(ref) if ref in ids else f"{ref} (not in captured timeline)"
            lines.append(f"| {item['summary']['id']} | {target} | {field} |")
    if not found:
        lines.extend(["", "No explicit references recognized by the current outline rules."])
    lines.extend(["", "## Sketch geometry outline", "",
                  "Coordinates below are native **sketch-local** coordinates (u, v). "
                  "Use the given world plane to transform them to XYZ. Full constraints, profiles and exact fields remain in the context."])
    for item in snapshot["sketches"]:
        d = item["detail"]
        lines.extend(["", f"### Sketch {item['summary']['id']}", ""])
        if d is None:
            lines.append("Geometry not captured.")
            continue
        lines.append("World plane: " + cell(compact(d.get("world_plane", "unknown"))))
        lines.extend(["", "| Curve ID | Type | Construction | Geometry (local) |", "| --- | --- | --- | --- |"])
        for curve in d.get("curves", []):
            geometry = {k: v for k, v in curve.items() if k not in ("id", "type", "construction", "fixed", "fully_constrained")}
            lines.append("| " + " | ".join(map(cell, [curve.get("id", "unknown"), curve.get("type", "unknown"), curve.get("construction", "unknown"), compact(geometry)])) + " |")
    lines.append("")
    return lines
