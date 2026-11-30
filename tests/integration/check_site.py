"""Smoke acceptance: actual published HTML, native files and evidence links."""
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile


def main():
    site = Path(sys.argv[1])
    manifest = json.loads((site / "data/project.json").read_text())
    rows = manifest["analyses"]
    assert len(rows) == 14, rows
    assert len({r["analysis"] for r in rows}) == 7
    assert (site / "index.html").is_file()

    for row in rows:
        owner, rev = row["analysis"], row["revision"]
        data = site / "data" / owner / rev
        path = site / "analysis" / owner / rev / "index.html"
        assert path.is_file(), path
        html = path.read_text()
        parser = _Links()
        parser.feed(html)
        assert "Feature history" in html and "Modeling hints" in html
        assert "Repeated design structures" in html
        assert "Download complete analysis (.zip)" in html and "Download analysis (.md)" in html
        assert html.index("Download complete analysis (.zip)") < html.index("data-hextra-search-id=\"design-overview\"")
        with ZipFile(data / "analysis.zip") as archive:
            assert archive.testzip() is None
            assert {"README.md", "report/report.md", "report/design-context.md", "report/recognition.json", "preview.png"} <= set(archive.namelist())
            assert not any(n.endswith(".sc") for n in archive.namelist())
            assert archive.read("report/report.md") == (data / "report/report.md").read_bytes()
            assert archive.read("report/recognition.json") == (data / "report/recognition.json").read_bytes()
            if "step_previews" in row:
                steps = json.loads((data / "steps/manifest.json").read_text())
                assert "steps/index.md" in archive.namelist()
                assert f"{rev}-steps/" in html
                gallery_html = (path.parent.parent / f"{rev}-steps/index.html").read_text()
                assert "Back to full analysis" in gallery_html
                assert html.index("data-hextra-search-id=\"native-timeline-step-views\"") < html.index("data-hextra-search-id=\"design-overview\"")
                for step in steps["steps"]:
                    if step["image"]:
                        assert step["image"] in html and step["image"] in gallery_html
                        assert archive.read("steps/" + step["image"]) == (data / "steps" / step["image"]).read_bytes()
        if owner == "wall-hook":
            assert row["forge_reproduction"] == "pass", row
            assert row["forge_parameter_review"] == "no_candidate", row
            review = json.loads((data / "reproduction/parametric/review.json").read_text())
            assert review["status"] == "no_candidate" and review["proposals"] == []
            reproduction = data / "reproduction"
            result = json.loads((reproduction / "reproduction.json").read_text())
            assert result["source_sha256"] == row["sha256"]
            assert result["checks_passed"] == result["checks_total"] == 10
            assert result["surface_status"] == "pass"
            assert result["surface_max_mm"] <= 0.05
            assert hashlib.sha256((reproduction / "model.sc").read_bytes()).hexdigest() == result["candidate_sha256"]
            assert f"{rev}-reproduction/" in html
            detail = (path.parent.parent / f"{rev}-reproduction/index.html").read_text()
            assert "Generated Forge model" in detail and "Native measurement and history checks" in detail
            assert "reproduction/preview.png" in detail and "reproduction/model.py" in detail
            assert "reproduction/model.sc" in detail
            assert "Independent sampled surface verification" in detail
            assert "reproduction/surface.json" in detail
            with ZipFile(data / "analysis.zip") as archive:
                assert archive.read("reproduction/surface.json") == (reproduction / "surface.json").read_bytes()
                assert archive.read("reproduction/model.py") == (reproduction / "model.py").read_bytes()
                assert archive.read("reproduction/comparison.json") == (reproduction / "comparison.json").read_bytes()
        else:
            assert "forge_reproduction" not in row
            assert "forge_parameter_review" not in row
        assert hashlib.sha256((data / "model.sc").read_bytes()).hexdigest() == row["sha256"]
        assert (data / "preview.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        for filename in ("preview.png", "model.sc", "report/snapshot.json", "report/hints.json", "report/recognition.json", "report/design-context.md", "capture/capture.json"):
            assert (data / filename).is_file()
            assert any(url.endswith(f"data/{owner}/{rev}/{filename}") for url in parser.urls), (path, filename)
        context = (path.parent.parent / f"{rev}-context/index.html").read_text()
        assert "Ordered native feature history" in context and "Sketch reconstruction" in context
        assert "Repeated design structures" in context
        assert f"{rev}-context/" in html
        assert "Design overview" in html and "Step-by-step construction" in html
        for diagram in (data / "report/sketches").glob("*.svg"):
            assert any(url.endswith(f"data/{owner}/{rev}/report/sketches/{diagram.name}") for url in parser.urls)
            assert diagram.read_text().startswith("<svg")
        if (data / "report/diff.json").exists():
            assert "Changes from previous checkpoint" in html
            assert any(url.endswith(f"data/{owner}/{rev}/report/diff.json") for url in parser.urls)
        print(owner, rev, "features", row["features"], "hints", row["hints"], flush=True)
    assert sum(1 for p in site.glob("data/*/*/report/diff.json")) == 7
    print("Verified 7 analysis owners, 14 rendered reports and previews, 7 revision diffs")


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag in ("a", "img"):
            self.urls.append(values.get("href") or values.get("src") or "")


if __name__ == "__main__":
    main()
