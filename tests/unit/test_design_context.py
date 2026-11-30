"""The context preserves arbitrary captured geometry rather than model-specific rules."""
import json
import re
import unittest
from unittest.mock import patch

from cad_analyzer.design_context import render_context


class ContextTests(unittest.TestCase):
    def test_exact_native_values_and_unknown_detail(self):
        feature = {"id": 8, "name": "Arbitrary", "type": "future",
                   "definition": {"unknown_selector": [0.123456789012345, 3]},
                   "omitted": ["unavailable"], "inputs": []}
        curve = {"id": "c1", "type": "unknown_curve", "control_points": [[1, 2], [3, 4]]}
        plane = {"origin": [1, 2, 3], "x_dir": [1, 0, 0], "y_dir": [0, 0, -1]}
        sketch = {"id": 9, "world_plane": plane, "curves": [curve], "points": [],
                  "constraints": [{"type": "coincident", "p": 0, "q": 1}], "extra": {"foo": 2}}
        snapshot = {
            "source": {"name": "test.sc"}, "document": {"units": "mm", "marker": 10},
            "coverage": {"scope": "selected", "feature_details": [8], "sketch_details": [9]},
            "features": [{"summary": {"id": 8}, "detail": feature},
                         {"summary": {"id": 9}, "detail": None}],
            "sketches": [{"summary": {"id": 9}, "detail": sketch}],
            "parameters": [{"name": "x", "expression": "y*2", "value": 4}], "parameter_cycles": [],
            "components": [], "bodies": [],
        }
        with patch("cad_analyzer.reporting.context.inventory", return_value={}), patch("cad_analyzer.reporting.context.observations", return_value=[]):
            md = render_context(snapshot, [])
        blocks = [json.loads(b) for b in re.findall(r"~~~json\n(.*?)\n~~~", md, re.S)]
        self.assertIn(feature, blocks)
        self.assertIn([curve], blocks)
        self.assertIn(sketch["constraints"], blocks)
        self.assertIn({"id": 9, "world_plane": plane, "extra": {"foo": 2}}, blocks)
        self.assertIn(snapshot["parameters"], blocks)
        self.assertIn("Detail not captured", md)
        self.assertLess(md.index("Step 1"), md.index("Step 2"))
