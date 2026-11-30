"""Check shared visual tokens in rendered Pages and retain review screenshots.

Use the existing rendered site; no CAD execution or production browser dependency.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from threading import Thread

from playwright.sync_api import sync_playwright


def main():
    site = Path(sys.argv[1]).resolve()
    output = Path(sys.argv[2])
    output.mkdir(parents=True, exist_ok=True)
    rows = json.loads((site / "data/project.json").read_text())["analyses"]
    wall = next(row for row in rows if row["analysis"] == "wall-hook")
    report = f"analysis/{wall['analysis']}/{wall['revision']}/"
    context = report.rstrip("/") + "-context/"
    # Serve the production baseURL path, not a file:// approximation.
    class Handler(SimpleHTTPRequestHandler):
        def translate_path(self, path):
            return super().translate_path(path.removeprefix("/tool.cad.analyzer"))

    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=site)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}/tool.cad.analyzer/"
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                try:
                    for name, route in (("home", ""), ("report", report), ("context", context)):
                        for width, height, size in ((1440, 1000, "desktop"), (390, 844, "mobile")):
                            page = browser.new_page(viewport={"width": width, "height": height})
                            page.goto(base + route, wait_until="networkidle")
                            for dark in (False, True):
                                mode = "dark" if dark else "light"
                                page.evaluate("(dark) => document.documentElement.classList.toggle('dark', dark)", dark)
                                page.wait_for_timeout(100)
                                page.screenshot(path=str(output / f"{name}-{size}-{mode}.png"))
                                _check(page, dark)
                            page.close()
                finally:
                    browser.close()
        finally:
            server.shutdown()


def _check(page, dark):
    style = page.evaluate("""() => {
        const header = document.querySelector('.hextra-nav-container-blur');
        const content = document.querySelector('.content');
        return {
            canvas: getComputedStyle(document.body).backgroundColor,
            font: getComputedStyle(document.body).fontFamily,
            header: header && getComputedStyle(header).backgroundColor,
            ink: content && getComputedStyle(content).color,
            width: document.documentElement.scrollWidth,
            viewport: innerWidth
        };
    }""")
    expected = {
        "canvas": "rgb(12, 20, 32)" if dark else "rgb(246, 248, 251)",
        "header": "rgb(16, 24, 39)" if dark else "rgb(255, 255, 255)",
        "ink": "rgb(226, 232, 240)" if dark else "rgb(24, 34, 53)",
    }
    for key, value in expected.items():
        assert style[key] == value, (key, style, value)
    assert "Segoe UI" in style["font"], style
    assert style["width"] <= style["viewport"] + 2, style


if __name__ == "__main__":
    main()
