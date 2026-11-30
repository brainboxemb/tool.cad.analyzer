"""Exercise edit evidence without importing Forge or launching a native engine."""
import copy
import unittest

from cad_analyzer.reproduction.parameter_review import compare_diameter_edit


class ParameterEditTests(unittest.TestCase):
    def test_selected_radii_change_and_other_values_stay_fixed(self):
        before, after = _snapshots()
        result = compare_diameter_edit(before, before, after, [3, 5], 3.4, 3.5)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["observed_radii_mm"], [1.75, 1.75])

    def test_other_input_change_prevents_pass(self):
        before, after = _snapshots()
        after["parameters"][3]["value"] = 6.1
        result = compare_diameter_edit(before, before, after, [3, 5], 3.4, 3.5)
        self.assertEqual(result["status"], "different")
        self.assertFalse(result["checks"]["feature_inputs_match_expected"])

    def test_unchanged_volume_prevents_pass(self):
        before, after = _snapshots()
        after["bodies"][0]["volume_mm3"] = before["bodies"][0]["volume_mm3"]
        result = compare_diameter_edit(before, before, after, [3, 5], 3.4, 3.5)
        self.assertFalse(result["checks"]["volume_decreases"])
        self.assertEqual(result["status"], "different")


def _snapshots():
    before = {"features": [], "parameters": [],
              "bodies": [{"closed": True, "volume_mm3": 100, "kernel": {"shells": 1}}]}
    for ident in (3, 5):
        before["features"].append({
            "summary": {"type": "CylinderFeature"},
            "detail": {"id": ident, "type_name": "CylinderFeature", "warning": None,
                       "definition": {"base": [ident, 0, 0], "operation": "cut"},
                       "inputs": [{"label": "Radius", "param": f"r{ident}"},
                                  {"label": "Height", "param": f"h{ident}"}]},
        })
        before["parameters"].extend([{"name": f"r{ident}", "value": 1.7},
                                     {"name": f"h{ident}", "value": 6}])
    after = copy.deepcopy(before)
    after["parameters"][0]["value"] = after["parameters"][2]["value"] = 1.75
    after["bodies"][0]["volume_mm3"] = 99
    return before, after
