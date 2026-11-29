"""Smoke acceptance: actual published HTML, native files and evidence links."""
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import sys

site = Path(sys.argv[1])
manifest = json.loads((site / "data/project.json").read_text())
rows = manifest["analyses"]
assert len(rows) == 14, rows
assert len({r["analysis"] for r in rows}) == 7
assert (site / "index.html").is_file()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag in ("a", "img"):
            self.urls.append(values.get("href") or values.get("src") or "")


for row in rows:
    owner, rev = row["analysis"], row["revision"]
    data = site / "data" / owner / rev
    path = site / "analysis" / owner / rev / "index.html"
    assert path.is_file(), path
    html = path.read_text()
    parser = Links()
    parser.feed(html)
    assert "Feature history" in html and "Modeling hints" in html
    assert hashlib.sha256((data / "model.sc").read_bytes()).hexdigest() == row["sha256"]
    assert (data / "preview.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    for filename in ("preview.png", "model.sc", "report/snapshot.json", "report/hints.json", "report/design-context.md", "capture/capture.json"):
        assert (data / filename).is_file()
        assert any(url.endswith(f"data/{owner}/{rev}/{filename}") for url in parser.urls), (path, filename)
    context = (path.parent.parent / f"{rev}-context/index.html").read_text()
    assert "Ordered native feature history" in context and "Sketch reconstruction" in context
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
