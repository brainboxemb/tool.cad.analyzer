"""Render captured timeline manifests as Markdown, without native engine calls."""

def markdown(manifest, prefix="steps/"):
    lines = ["## Native timeline step views", "",
             "Regenerated timeline prefixes, not recordings of the original editing session. "
             "Each native preview is independently framed. Suppressed entries retain their saved state.", ""]
    for row in manifest["steps"]:
        lines += [f"### Step {row['step']} — feature {row['feature_id']}", "",
                  f"State: {row['state']}.", ""]
        if row.get("image"):
            lines += [f"![Native step {row['step']}]({prefix}{row['image']})", ""]
        if row.get("reason"):
            lines += [row["reason"], ""]
    lines += [f"[Step preview manifest]({prefix}manifest.json)", ""]
    return "\n".join(lines)


def gallery(manifest, prefix="steps/"):
    """Compact three-column Markdown image table, with full-size PNG links."""
    cells = []
    for row in manifest["steps"]:
        title = str(row["name"]).replace("&", "&amp;").replace("|", "&#124;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", " ").replace("[", "&#91;").replace("]", "&#93;")
        caption = f"**{row['step']:02d}. {title}**"
        if row.get("image"):
            url = prefix + row["image"]
            image = f"[![Step {row['step']}]({url})]({url})"
            cells.append(image + " " + caption)
        else:
            cells.append(caption + " — " + row["state"])
    lines = ["| | | |", "| --- | --- | --- |"]
    for i in range(0, len(cells), 3):
        batch = cells[i:i+3]
        lines.append("| " + " | ".join(batch + [""] * (3-len(batch))) + " |")
    return "\n".join(lines)
