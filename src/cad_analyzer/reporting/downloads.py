"""Portable analysis export. Native source remains a separate download."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED


def package_analysis(folder: Path) -> Path:
    """Archive reports, sketches, native evidence and images with relative paths.

    Consumers may repeat this after adding revision metadata. Exclude native
    design bytes and temporary model checkpoints; the source is a separate asset.
    """
    folder = Path(folder)
    target = folder / "analysis.zip"
    readme = (
        "# CAD analysis\n\n"
        "Open report/report.md for the construction guide and "
        "report/design-context.md for complete reconstruction context.\n\n"
        "preview.png shows the saved model. If present, steps/index.md "
        "lists native timeline views and links their images. "
        "The capture and report JSON files preserve technical evidence.\n\n"
        "revision.yml, when present, records designer-maintained revision metadata. "
        "The native .sc files are separate downloads, not included in this archive.\n"
    )
    paths = [folder / "preview.png"]
    for part in ("report", "capture", "steps", "reproduction"):
        paths.extend(p for p in (folder / part).rglob("*") if p.is_file())
    register = folder.parent / "revision.yml"
    with ZipFile(target, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        archive.writestr("README.md", readme)
        for path in sorted(paths):
            if path.suffix.lower() not in (".sc", ".zip"):
                archive.write(path, path.relative_to(folder).as_posix())
        if register.is_file():
            archive.write(register, "revision.yml")
    return target
