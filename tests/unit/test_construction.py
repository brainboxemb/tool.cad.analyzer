"""Check generic outlines, not recognition of named catalog models."""
import unittest
from cad_analyzer.construction import construction_outline, definition_summary


class OutlineTests(unittest.TestCase):
    def test_explicit_references_and_unknown_fields(self):
        snapshot = {"features": [
            {"summary": {"id": 7, "name": "any", "type": "Sketch"}, "detail": None},
            {"summary": {"id": 8, "type": "ExtrudeFeature"}, "detail": {
                "type": "extrude", "definition": {"sketch": 7, "extent": {"distance": "x*2"}, "future": 42}}},
            {"summary": {"id": 9}, "detail": {"type": "future", "definition": {"sketch": 7}}},
            {"summary": {"id": 10}, "detail": {"type": "pattern", "definition": {"features": [8, 99]}}},
        ], "sketches": []}
        md = "\n".join(construction_outline(snapshot))
        self.assertIn("| 8 | 7 | sketch |", md)
        self.assertNotIn("| 9 | 7 | sketch |", md)
        self.assertIn("| 10 | 99 (not in captured timeline) | features |", md)
        self.assertIn("future: 42", md)
        self.assertIn("Definition not captured", md)
        self.assertIn('distance="x*2"', md)

    def test_selection_summary_only(self):
        self.assertIn("edges: 3 selectors", definition_summary({"edges": [[1,2,3]] * 3}))
        self.assertIn('"unknown"', definition_summary({"new_field": "unknown"}))
