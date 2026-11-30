"""Build a saved-design project into portable Hugo source and evidence assets."""
from __future__ import annotations

from pathlib import Path
import re
import shutil

from .adapters.solidcraft import capture, run_cli, sha256, write_json
from .analysis import compare
from .model import read_json
from .reporting import report
from .step_previews import preview_steps, markdown as step_markdown
from .pages import initialize_site, write_revision, write_catalog, page, label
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


def preview(source, target, cli):
    run_cli(cli, ["snapshot", str(source), "--out", str(target), "--width", "800",
                  "--height", "600", "--no-grid", "--no-axes"])
    with target.open("rb") as stream:
        if stream.read(8) != PNG_HEADER:
            raise ValueError("Native preview is not a PNG")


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
    initialize_site(out)
    content, static = out / "content", out / "static"
    rows = []
    for owner, inputs in cases:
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
            write_revision(content, folder, owner, revision,
                           source.relative_to(project).as_posix(), manifest, steps, delta)
            row = {"analysis": owner, "revision": revision, "input": source.relative_to(project).as_posix(),
                   "sha256": digest, "features": len(snap["features"]), "sketches": len(snap["sketches"]),
                   "hints": len(hints), "inspection_batches": manifest["inspection_runtime_starts"]}
            if steps is not None:
                row["step_previews"] = {"count": len(steps["steps"]), "images": sum(bool(s["image"]) for s in steps["steps"])}
            rows.append(row)
            previous = snap
    write_catalog(content, cases, rows, title, source_ref)
    write_json(static / "data/project.json", {"schema": "project/0.1", "source_ref": source_ref, "analyses": rows})
    print(f"Built {len(cases)} analysis owners and {len(rows)} saved designs into {out}", flush=True)
