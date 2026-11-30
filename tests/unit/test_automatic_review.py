"""Automatic review selection must not depend on consumer feature settings."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cad_analyzer.reproduction.parameter_review import review_parameters

MODULE = "cad_analyzer.reproduction.parameter_review"


class AutomaticReviewTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.native = self.root / "source.sc"
        self.native.write_bytes(b"native")
        self.digest = hashlib.sha256(b"native").hexdigest()
        self.snapshot = {"source": {"sha256": self.digest}}
        self.baseline = self.root / "baseline"
        self.baseline.mkdir()
        (self.baseline / "reproduction.json").write_text(json.dumps({
            "status": "pass", "source_sha256": self.digest,
        }))
        (self.baseline / "mapping.json").write_text("{}")
        self.out = self.root / "review"

    def test_select_largest_family_then_smallest_diameter(self):
        proposals = [
            {"fields": ["a", "b"], "feature_ids": [1, 2], "default_mm": 1.0},
            {"fields": ["a", "b", "c"], "feature_ids": [3, 4, 5], "default_mm": 6.0},
            {"fields": ["a", "b", "c"], "feature_ids": [6, 7, 8], "default_mm": 4.0},
        ]
        with patch(MODULE + ".propose_sharing", return_value=proposals), patch(
            MODULE + ".qualify_shared_diameter", return_value={
                "status": "pass", "source_sha256": self.digest, "source_unchanged": True,
            }
        ) as qualify:
            result = review_parameters(
                self.native, self.snapshot, {}, self.baseline, self.out,
            )
        qualify.assert_called_once_with(
            self.native, self.snapshot, self.baseline, self.out,
            feature_ids=[6, 7, 8], diameter_mm=4.1, cli="solidcraft-cli",
        )
        self.assertEqual(result["status"], "pass")
        self.assertEqual(len(result["proposals"]), 3)
        self.assertEqual(result["test_delta_mm"], 0.1)
        self.assertEqual(json.loads((self.out / "review.json").read_text()), result)

    def test_no_candidate_does_not_launch_native_replay(self):
        with patch(MODULE + ".propose_sharing", return_value=[]), patch(
            MODULE + ".qualify_shared_diameter"
        ) as qualify:
            result = review_parameters(
                self.native, self.snapshot, {}, self.baseline, self.out,
            )
        qualify.assert_not_called()
        self.assertEqual(result["status"], "no_candidate")
        self.assertTrue(result["source_unchanged"])

    def test_failed_baseline_never_attempts_optimization(self):
        (self.baseline / "reproduction.json").write_text(json.dumps({
            "status": "unsupported", "source_sha256": self.digest,
        }))
        with patch(MODULE + ".propose_sharing") as propose, patch(
            MODULE + ".qualify_shared_diameter"
        ) as qualify:
            result = review_parameters(
                self.native, self.snapshot, {}, self.baseline, self.out,
            )
        propose.assert_not_called()
        qualify.assert_not_called()
        self.assertEqual(result["status"], "blocked")

    def test_candidate_failure_does_not_change_baseline(self):
        before = (self.baseline / "reproduction.json").read_bytes()
        proposal = {"fields": ["a", "b"], "feature_ids": [1, 2], "default_mm": 2.0}
        with patch(MODULE + ".propose_sharing", return_value=[proposal]), patch(
            MODULE + ".qualify_shared_diameter", side_effect=RuntimeError("test failure")
        ):
            result = review_parameters(
                self.native, self.snapshot, {}, self.baseline, self.out,
            )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual((self.baseline / "reproduction.json").read_bytes(), before)
