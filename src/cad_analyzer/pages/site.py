"""Render saved-design analysis data as Hugo Markdown pages.

No CAD calls, capture, or project discovery belong here.
"""
import json
from pathlib import Path
import shutil

from .timeline import gallery, markdown as step_markdown
from .reproduction import render_reproduction


def initialize_site(out: Path):
    """Copy the packaged Hugo shell to a new output directory."""
    shutil.copytree(Path(__file__).resolve().parents[1] / "site", out)


def write_revision(content, folder, owner, revision, source_path, manifest, steps, delta, *, reproduction=None):
    """Write the analysis, reconstruction context and optional gallery pages."""
    prefix = f"../../../data/{owner}/{revision}/"
    links = [f"[Native .sc]({prefix}model.sc)", f"[Capture manifest]({prefix}capture/capture.json)"]
    links.extend(f"[{name}]({prefix}report/{name})" for name in
                 ("snapshot.json", "assembly.json", "patterns.json", "recognition.json", "hints.json", "report.md", "design-context.md"))
    for batch in manifest["batches"]:
        for key in ("requests", "responses"):
            filename = batch[key]
            links.append(f"[{filename}]({prefix}capture/{filename})")
    if delta is not None:
        links.append(f"[diff.json]({prefix}report/diff.json)")
    quick = [f"**[Download complete analysis (.zip)]({prefix}analysis.zip)**",
             f"[Download analysis (.md)]({prefix}report/report.md)",
             f"[Download AI reconstruction context (.md)]({prefix}report/design-context.md)",
             f"[Native model (.sc)]({prefix}model.sc)"]
    if steps is not None:
        quick.append(f"**[View all {len(steps['steps'])} construction steps](../{revision}-steps/)**")
    reproduction_text = ""
    if reproduction is not None:
        quick.append(f"**[Forge reproduction — {reproduction['status']}](../{revision}-reproduction/)**")
        reproduction_text = ("## Forge reproduction\n\n" +
                             f"Status: **{reproduction['status']}**. " +
                             f"[View generated model and verification](../{revision}-reproduction/).\n")
        page(content / "analysis" / owner / f"{revision}-reproduction" / "index.md",
             "Forge reproduction", f"[Back to full analysis](../{revision}/)\n\n" +
             render_reproduction(folder, prefix, reproduction))
    gallery_text = ("## Native timeline step views\n\n" + gallery(steps, prefix + "steps/") +
                    f"\n\n[Open full-size step gallery](../{revision}-steps/)\n") if steps is not None else ""
    text = "\n".join(["[All checkpoints](../)", "", " · ".join(quick), "",
                      f"![Native SolidCraft preview]({prefix}preview.png)", "",
                      reproduction_text,
                      gallery_text,
                      f"Source file: {source_path}", "",
                      f"**Rebuild this design:** [Read complete design context](../{revision}-context/) or "
                      f"[download the standalone Markdown context]({prefix}report/design-context.md).", "",
                      (folder / "report/report.md").read_text(encoding="utf-8").removeprefix("# CAD design analysis\n").replace("](sketches/", f"]({prefix}report/sketches/"), "",
                      "## Technical evidence and downloads", "", " · ".join(links)])
    if steps is not None:
        page(content / "analysis" / owner / f"{revision}-steps" / "index.md",
             f"{label(owner)} — construction steps",
             f"[Back to full analysis](../{revision}/)\n\n" + step_markdown(steps, prefix + "steps/"))
    if delta is not None:
        text += "\n" + _delta_text(delta)
    page(content / "analysis" / owner / revision / "index.md", f"{label(owner)} — {label(revision)}", text)
    page(content / "analysis" / owner / f"{revision}-context" / "index.md",
         "Design reconstruction context",
         (folder / "report/design-context.md").read_text(encoding="utf-8").removeprefix("# Design reconstruction context\n"))


def write_catalog(content, cases, rows, title, source_ref):
    """Write owner indexes and the site landing page from completed report rows."""
    home = ["# Saved-design analyses", "", "Native SolidCraft reports, previews and downloadable evidence.",
            "", f"Source revision: {source_ref or 'not supplied'}", "",
            "| Analysis | Checkpoints | Latest feature count | Hints |", "| --- | ---: | ---: | ---: |"]
    by_owner = {}
    for row in rows:
        by_owner.setdefault(row["analysis"], []).append(row)
    for owner, inputs in cases:
        summary = ["[All analyses](../)", "", "| Checkpoint | Features | Sketches | Hints |",
                   "| --- | ---: | ---: | ---: |"]
        owner_rows = by_owner[owner]
        for row in owner_rows:
            revision = row["revision"]
            summary.append(f"| [{label(revision)}]({revision}/) | {row['features']} | {row['sketches']} | {row['hints']} |")
        page(content / "analysis" / owner / "_index.md", label(owner), "\n".join(summary))
        latest = owner_rows[-1]
        home.append(f"| [{label(owner)}](analysis/{owner}/) | {len(inputs)} | {latest['features']} | {latest['hints']} |")
    home += ["", "[Analysis catalog](analysis/)", "",
             "Reports describe saved states and evidence-based suggestions. They do not prove full geometric equivalence."]
    page(content / "_index.md", title, "\n".join(home))
    page(content / "analysis/_index.md", "Analysis catalog", "\n".join(
        f"- [{label(owner)}]({owner}/)" for owner, _ in cases))


def label(slug):
    return slug.replace("-", " ").capitalize()


def page(path, title, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    # JSON string quoting is valid YAML scalar syntax.
    path.write_text(f"---\ntitle: {json.dumps(title, ensure_ascii=False)}\n---\n\n{body.rstrip()}\n", encoding="utf-8")


def _delta_text(delta):
    lines = ["## Changes from previous checkpoint", "",
             "Feature identity matching follows the explicitly declared revision folder.", "",
             "| Section | Added | Removed | Modified |", "| --- | ---: | ---: | ---: |"]
    sections = [("Features", delta["features"]), ("Parameters", delta["parameters"]),
                ("Sketches", delta["sketch_summaries"])]
    sections += [(f"Assembly {key}", val) for key, val in delta["assembly"].items()]
    for name, row in sections:
        lines.append(f"| {name} | {len(row['added'])} | {len(row['removed'])} | {len(row['modified'])} |")
    lines += ["", f"Feature definitions changed: {len(delta['feature_definition_changes'])}. "
              f"Bodies with changed measurements: {len(delta['bodies']['measurement_changes'])}.",
              "", "See diff.json for the complete field-level changes.", ""]
    return "\n".join(lines)


