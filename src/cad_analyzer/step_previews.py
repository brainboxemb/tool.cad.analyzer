"""Opt-in native timeline-prefix views, not original edit chronology."""
from pathlib import Path
from tempfile import TemporaryDirectory
from .adapters.solidcraft import command, _batch, run_cli, sha256, write_json

PNG_HEADER = b"\x89PNG\r\n\x1a\n"


def preview_steps(model, snapshot, out, *, cli="solidcraft-cli"):
    """Save temporary prefixes in a disposable session; retain only PNGs and evidence."""
    model, out = Path(model).resolve(strict=True), Path(out).resolve()
    before = sha256(model)
    if before != snapshot["source"]["sha256"]:
        raise ValueError("Timeline preview source differs from captured snapshot")
    marker = snapshot["document"]["marker"]
    features = snapshot["features"]
    if type(marker) is not int or not 0 <= marker <= len(features):
        raise ValueError("Unknown saved timeline marker convention")
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    with TemporaryDirectory(prefix="cad-prefix-") as temporary:
        temp = Path(temporary)
        requests, checkpoints = [], []
        for position, item in enumerate(features, 1):
            feature = item["summary"]
            row = {"step": position, "feature_id": feature["id"], "name": feature["name"],
                   "state": "suppressed" if feature.get("suppressed") else "active",
                   "image": None}
            rows.append(row)
            if position > marker or feature.get("rolled_back"):
                row.update(state="rolled back", reason="Outside the saved active history")
                continue
            checkpoint = temp / f"step-{position:03d}.sc"
            checkpoints.append((row, checkpoint))
            requests.extend([command("timeline.roll_to", position=position),
                             command("document.inspect", measure=True, timeline="summary"),
                             command("file.save_as", path=str(checkpoint), cache=True)])
        if requests:
            raw, _ = _batch(model, out, cli, requests)
            for i, (row, checkpoint) in enumerate(checkpoints):
                _, inspected, _ = raw[3*i:3*i+3]
                if inspected.get("marker") != row["step"] or not checkpoint.is_file():
                    raise ValueError(f"Native marker or checkpoint mismatch at step {row['step']}")
                bodies = inspected.get("bodies")
                if not isinstance(bodies, list):
                    raise ValueError("Native body inventory not captured")
                row["bodies"] = len(bodies)
                row["body_volumes_mm3"] = [b.get("volume_mm3") for b in bodies]
                row["marker"] = inspected["marker"]
                row["checkpoint_sha256"] = sha256(checkpoint)
                name = f"step-{row['step']:03d}-feature-{row['feature_id']}.png"
                target = out / name
                try:
                    run_cli(cli, ["snapshot", str(checkpoint), "--out", str(target),
                                  "--width", "800", "--height", "600", "--no-grid", "--no-axes"])
                    with target.open("rb") as stream:
                        if stream.read(8) != PNG_HEADER:
                            raise ValueError("Invalid native step PNG")
                except (RuntimeError, ValueError, OSError) as exc:
                    if bodies:
                        raise
                    target.unlink(missing_ok=True)
                    row["reason"] = "Native snapshot unavailable without solid bodies; consult the sketch view."
                    row["snapshot_error"] = str(exc)
                else:
                    row["image"] = name
                    row["image_sha256"] = sha256(target)
                    if not bodies:
                        row["reason"] = "No solid bodies at this step; consult the sketch view for exact geometry."
    if sha256(model) != before:
        raise RuntimeError("Source file changed during step preview generation")
    manifest = {"schema": "step-previews/1", "source_sha256": before,
                "saved_marker": marker, "source_unchanged": True, "steps": rows,
                "camera": "Native snapshot auto-fit per prefix; not a fixed comparison camera"}
    write_json(out / "manifest.json", manifest)
    return manifest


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
