"""Project ownership, explicit lineage and output-path contracts."""
from pathlib import Path
import tempfile
import unittest

from cad_analyzer.project import discover


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def add(self, name):
        p = self.root / "analysis" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"native")
        return p

    def test_owner_and_explicit_order(self):
        self.add("plate/revisions/003-last.sc")
        self.add("plate/revisions/001-first.sc")
        self.add("other/model.sc")
        rows = discover(self.root)
        self.assertEqual([x[0] for x in rows], ["other", "plate"])
        self.assertEqual([x[0] for x in rows[1][1]], ["001-first", "003-last"])

    def test_mixed_and_duplicate_inputs_rejected(self):
        self.add("plate/model.sc")
        self.add("plate/revisions/001-first.sc")
        with self.assertRaises(ValueError):
            discover(self.root)
        (self.root / "analysis/plate/model.sc").unlink()
        self.add("plate/revisions/001-duplicate.sc")
        with self.assertRaises(ValueError):
            discover(self.root)

    def test_unrelated_root_native_rejected(self):
        self.add("orphan.sc")
        with self.assertRaises(ValueError):
            discover(self.root)
