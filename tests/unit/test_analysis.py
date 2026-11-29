"""Cheap structural checks: identity, unknowns, and measurement noise."""
import unittest

from cad_analyzer.analysis import changes, measurement_equal
from cad_analyzer.model import indexed


class AnalysisTests(unittest.TestCase):
    def test_duplicate_identity_rejected(self):
        with self.assertRaises(ValueError):
            indexed([{"id": 1}, {"id": 1}], "id")

    def test_rename_retains_identity(self):
        result = changes([{"id": 1, "name": "a"}], [{"id": 1, "name": "b"}], "id")
        self.assertEqual(result["added"], [])
        self.assertEqual(result["removed"], [])
        self.assertEqual(result["modified"][0]["fields"]["name"]["after"], "b")

    def test_unknown_is_not_null(self):
        result = changes([{"id": 1}], [{"id": 1, "value": None}], "id")
        self.assertFalse(result["modified"][0]["fields"]["value"]["before_present"])

    def test_float_noise(self):
        self.assertTrue(measurement_equal({"min": [0.0]}, {"min": [-1e-30]}))
        self.assertFalse(measurement_equal(4800.0, 4598.938))
