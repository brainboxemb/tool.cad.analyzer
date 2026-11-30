"""Reproduction status, immutability and optional dependency contracts."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cad_analyzer.reproduction.runner import reproduce


class ReproductionRunnerTests(unittest.TestCase):
    def test_unsupported_is_explicit_and_never_calls_forge(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            native = root / "model.sc"
            native.write_bytes(b"native")
            digest = hashlib.sha256(b"native").hexdigest()
            snapshot = {"schema": "unknown", "source": {"sha256": digest}}
            result = reproduce(native, snapshot, root / "reproduction")
            self.assertEqual(result["status"], "unsupported")
            self.assertTrue(result["source_unchanged"])
            self.assertEqual(native.read_bytes(), b"native")
            self.assertFalse((root / "reproduction/model.py").exists())
            self.assertTrue((root / "reproduction/reproduction.json").exists())

    def test_changed_input_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            native = root / "model.sc"
            native.write_bytes(b"native")
            with self.assertRaises(ValueError):
                reproduce(native, {"source": {"sha256": "wrong"}}, root / "reproduction")
            self.assertFalse((root / "reproduction").exists())

    def test_translation_failure_cannot_be_a_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            native = root / "model.sc"
            native.write_bytes(b"native")
            snapshot = {"source": {"sha256": hashlib.sha256(b"native").hexdigest()}}
            with patch("cad_analyzer.reproduction.runner.translate", side_effect=RuntimeError("test")):
                result = reproduce(native, snapshot, root / "reproduction")
            self.assertEqual(result["status"], "blocked")
            self.assertIn("test", result["reason"])
