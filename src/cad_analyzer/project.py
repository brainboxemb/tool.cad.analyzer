"""Build a saved-design project into portable Hugo source and evidence assets."""
from __future__ import annotations

import json
from pathlib import Path
import re
import shutil

from .adapters.solidcraft import capture, run_cli, sha256, write_json
from .analysis import compare
from .model import read_json
from .reporting import report
from .step_previews import preview_steps, markdown as step_markdown, gallery
from .downloads import package_analysis

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
REVISION = re.compile(r"([0-9]{3})-[a-z0-9]+(?:-[a-z0-9]+)*")
PNG_HEADER = b"\x89PNG\r\n\x1a\n"


def discover(project: Path):
    """The owner folder is the boundary; never infer lineage across owners."""
    analysis = project / "analysis"
    if not analysis.is_dir() or analysis.is_symlink():
        raise ValueError("Project needs a real analysis/ directory")
    cases = []
    for owner in sorted(analysis.iterdir()):
        if not owner.is_dir():
            if owner.suffix.lower() == ".sc":
                raise ValueError(f"Native design must be in an analysis owner: {owner}")
            continue
        if owner.is_symlink() or not SLUG.fullmatch(owner.name):
            raise ValueError(f"Invalid analysis owner: {owner}")
        model, revisions = owner / "model.sc", owner / "revisions"
        if model.exists() and revisions.exists():
            raise ValueError(f"Choose model.sc OR revisions/ in {owner}")
        if model.is_file() and not model.is_symlink():
            inputs = [("model", model)]
        elif revisions.is_dir() and not revisions.is_symlink():
            inputs = []
            seen = set()
            for item in sorted(revisions.iterdir()):
                if item.suffix.lower() != ".sc":
                    continue
                match = REVISION.fullmatch(item.stem)
                if item.suffix != ".sc" or not match or item.is_symlink() or not item.is_file() or match[1] in seen:
                    raise ValueError(f"Invalid or duplicate revision: {item}")
                seen.add(match[1])
                inputs.append((item.stem, item))
            if not inputs:
                raise ValueError(f"No revisions in {owner}")
        else:
            raise ValueError(f"Missing model.sc or revisions/ in {owner}")
        if any(p.suffix.lower() == ".sc" and p != model for p in owner.iterdir()):
            raise ValueError(f"Unexpected native file directly under {owner}")
        cases.append((owner.name, inputs))
    if not cases:
        raise ValueError("No analysis owners")
    return cases


def label(slug):
    return slug.replace("-", " ").capitalize()


def page(path, title, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    # JSON string quoting is valid YAML scalar syntax.
    path.write_text(f"---\ntitle: {json.dumps(title, ensure_ascii=False)}\n---\n\n{body.rstrip()}\n", encoding="utf-8")


def preview(source, target, cli):
    run_cli(cli, ["snapshot", str(source), "--out", str(target), "--width", "800",
                  "--height", "600", "--no-grid", "--no-axes"])
    with target.open("rb") as stream:
        if stream.read(8) != PNG_HEADER:
            raise ValueError("Native preview is not a PNG")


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


def build_project(project: Path, out: Path, *, cli="solidcraft-cli", title="CAD Analysis", source_ref=None, step_previews=()):
    project, out = project.resolve(strict=True), out.resolve()
    cases = discover(project)
    selected = set(step_previews)
    if not selected <= {owner for owner, _ in cases}:
        raise ValueError("Unknown step-preview owner")
    if out == project or out.is_relative_to(project / "analysis"):
        raise ValueError("Output must be outside the analysis input tree")
    if out.exists():
        raise FileExistsError(out)
    # The shipped site shell is shared by smoke projects and external consumers.
    shutil.copytree(Path(__file__).with_name("site"), out)
    content, static = out / "content", out / "static"
    rows = []
    home = ["# Saved-design analyses", "", "Native SolidCraft reports, previews and downloadable evidence.",
            "", f"Source revision: {source_ref or 'not supplied'}", "",
            "| Analysis | Checkpoints | Latest feature count | Hints |", "| --- | ---: | ---: | ---: |"]
    for owner, inputs in cases:
        summary = [f"[All analyses](../)", "", "| Checkpoint | Features | Sketches | Hints |",
                   "| --- | ---: | ---: | ---: |"]
        previous = None
        for revision, source in inputs:
            folder = static / "data" / owner / revision
            folder.mkdir(parents=True)
            # Copy the exact saved bytes once. Analysis and rendering both use
            # that immutable copy; never rewrite or interpret the source archive.
            digest = sha256(source)
            native = folder / "model.sc"
            shutil.copyfile(source, native)
            if sha256(native) != digest or sha256(source) != digest:
                raise RuntimeError(f"Source changed while copying {source}")
            manifest = capture(native, folder / "capture", cli=cli)
            snap = report(folder / "capture", folder / "report")
            if manifest["source_sha256"] != digest:
                raise RuntimeError("Capture source hash mismatch")
            preview(native, folder / "preview.png", cli)
            steps = preview_steps(native, snap, folder / "steps", cli=cli) if owner in selected else None
            if sha256(native) != digest or sha256(source) != digest:
                raise RuntimeError("Source changed during project build")
            delta = compare(previous, snap) if previous is not None else None
            if delta is not None:
                write_json(folder / "report/diff.json", delta)
            if steps is not None:
                (folder / "steps/index.md").write_text(step_markdown(steps, ""), encoding="utf-8")
            package_analysis(folder)
            hints = read_json(folder / "report/hints.json")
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
            gallery_text = ("## Native timeline step views\n\n" + gallery(steps, prefix + "steps/") +
                            f"\n\n[Open full-size step gallery](../{revision}-steps/)\n") if steps is not None else ""
            text = "\n".join(["[All checkpoints](../)", "", " · ".join(quick), "",
                              f"![Native SolidCraft preview]({prefix}preview.png)", "",
                              gallery_text,
                              f"Source file: {source.relative_to(project).as_posix()}", "",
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
            row = {"analysis": owner, "revision": revision, "input": source.relative_to(project).as_posix(),
                   "sha256": digest, "features": len(snap["features"]), "sketches": len(snap["sketches"]),
                   "hints": len(hints), "inspection_batches": manifest["inspection_runtime_starts"]}
            if steps is not None:
                row["step_previews"] = {"count": len(steps["steps"]), "images": sum(bool(s["image"]) for s in steps["steps"])}
            rows.append(row)
            summary.append(f"| [{label(revision)}]({revision}/) | {row['features']} | {row['sketches']} | {row['hints']} |")
            previous = snap
        page(content / "analysis" / owner / "_index.md", label(owner), "\n".join(summary))
        home.append(f"| [{label(owner)}](analysis/{owner}/) | {len(inputs)} | {row['features']} | {row['hints']} |")
    home += ["", "[Analysis catalog](analysis/)", "",
             "Reports describe saved states and evidence-based suggestions. They do not prove full geometric equivalence."]
    page(content / "_index.md", title, "\n".join(home))
    page(content / "analysis/_index.md", "Analysis catalog", "\n".join(
        f"- [{label(owner)}]({owner}/)" for owner, _ in cases))
    write_json(static / "data/project.json", {"schema": "project/0.1", "source_ref": source_ref, "analyses": rows})
    print(f"Built {len(cases)} analysis owners and {len(rows)} saved designs into {out}", flush=True)
