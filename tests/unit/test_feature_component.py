"""Native component ownership must be evidence-based."""
import unittest

from cad_analyzer.model import feature_component


class FeatureComponentTests(unittest.TestCase):
    def test_explicit_and_inventory_owner(self):
        detail = {"type_name": "Sketch", "name": "Profile", "definition": {"component": 3}}
        self.assertEqual(feature_component(detail, []), 3)
        detail["definition"] = {}
        self.assertEqual(feature_component(detail, [
            {"id": 4, "features": ["Profile"]}, {"id": 0, "sketches": ["Profile"]},
        ]), 0)

    def test_missing_ambiguous_or_invalid_owner(self):
        detail = {"type_name": "CylinderFeature", "name": "Cut", "definition": {}}
        for inventory in ([], [{"id": 0, "features": ["Cut"]}, {"id": 1, "features": ["Cut"]}],
                          [{"id": True, "features": ["Cut"]}]):
            with self.subTest(inventory=inventory), self.assertRaises(ValueError):
                feature_component(detail, inventory)
        detail["definition"]["component"] = None
        with self.assertRaises(ValueError):
            feature_component(detail, [{"id": 0, "features": ["Cut"]}])
