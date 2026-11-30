"""Offline presentation contracts; no native CLI or Hugo runtime required."""
from pathlib import Path
import tempfile
import unittest

from cad_analyzer.pages.site import initialize_site, write_catalog, write_revision
from cad_analyzer.pages.timeline import gallery, markdown
from cad_analyzer import project, step_previews


class PresentationTests(unittest.TestCase):
    def test_existing_consumer_imports(self):
        from cad_analyzer.pages.site import page
        from cad_analyzer.adapters.solidcraft_previews import preview_steps

        self.assertIs(project.page, page)
        self.assertIs(step_previews.preview_steps, preview_steps)
        self.assertIs(step_previews.gallery, gallery)
        self.assertIs(step_previews.markdown, markdown)

    def test_revision_and_catalog_from_completed_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "site"
            initialize_site(out)
            self.assertTrue((out / "hugo.toml").is_file())
            content = out / "content"
            folder = out / "static/data/plate/001-first"
            report = folder / "report"
            report.mkdir(parents=True)
            (report / "report.md").write_text(
                "# CAD design analysis\n\n## Design overview\n\n![Sketch](sketches/sketch-1.svg)\n",
                encoding="utf-8")
            (report / "design-context.md").write_text(
                "# Design reconstruction context\n\nExact native data.\n",
                encoding="utf-8")
            steps = {"steps": [{"step": 1, "feature_id": 1, "name": "Sketch",
                                "state": "active", "image": "step-001.png"}]}
            write_revision(content, folder, "plate", "001-first",
                           "analysis/plate/revisions/001-first.sc",
                           {"batches": []}, steps, None)
            cases = [("plate", [("001-first", Path("model.sc"))])]
            rows = [{"analysis": "plate", "revision": "001-first",
                     "features": 1, "sketches": 1, "hints": 0}]
            write_catalog(content, cases, rows, "CAD Analysis", "source")
            owner = content / "analysis/plate"
            main = (owner / "001-first/index.md").read_text(encoding="utf-8")
            self.assertIn("recognition.json", main)
            self.assertIn("../../../data/plate/001-first/report/sketches/sketch-1.svg", main)
            self.assertLess(main.index("Native timeline step views"), main.index("Design overview"))
            self.assertIn("Exact native data.",
                          (owner / "001-first-context/index.md").read_text(encoding="utf-8"))
            self.assertIn("step-001.png",
                          (owner / "001-first-steps/index.md").read_text(encoding="utf-8"))
            self.assertIn("[001 first](001-first/)",
                          (owner / "_index.md").read_text(encoding="utf-8"))
            self.assertIn("Source revision: source",
                          (content / "_index.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
