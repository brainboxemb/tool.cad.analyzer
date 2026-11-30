"""Offline contract for conservative sharing of generated cylinder diameters."""
import ast
import copy
import unittest

from cad_analyzer.reproduction.parametric import generate_candidate, generate_combined_candidate, propose_sharing


class ParametricTests(unittest.TestCase):
    def setUp(self):
        self.snapshot, self.recognition, self.mapping = _fixture()

    def test_exact_native_expression_is_review_evidence(self):
        proposals = propose_sharing(self.snapshot, self.recognition, self.mapping)
        self.assertEqual(len(proposals), 1)
        self.assertEqual(proposals[0]["feature_ids"], [3, 5])
        self.assertEqual(proposals[0]["parameter"], "cut_3_5_diameter")
        self.assertEqual(proposals[0]["default_mm"], 4.0)
        self.assertEqual(proposals[0]["confidence"], "review_candidate")

    def test_equal_values_without_matching_expression_are_not_enough(self):
        self.mapping["scalar_fields"][2]["native_expression"] = "other / 2"
        self.assertEqual(propose_sharing(self.snapshot, self.recognition, self.mapping), [])

    def test_literal_only_expression_is_not_evidence(self):
        for row in self.mapping["scalar_fields"][::2]:
            row["native_expression"] = "2"
        self.assertEqual(propose_sharing(self.snapshot, self.recognition, self.mapping), [])

    def test_warning_or_different_target_or_axis_is_rejected(self):
        for change in ("warning", "target", "axis", "height"):
            snapshot, recognition, mapping = copy.deepcopy(
                (self.snapshot, self.recognition, self.mapping)
            )
            if change == "warning":
                recognition["groups"][0]["members"][1]["warning"] = "empty cut"
            elif change == "target":
                snapshot["features"][1]["detail"]["definition"]["participants"] = ["other"]
            elif change == "axis":
                snapshot["features"][1]["detail"]["definition"]["axis"] = [0, 0, 1]
            else:
                mapping["scalar_fields"][3]["emitted_value"] = 6.01
            self.assertEqual(propose_sharing(snapshot, recognition, mapping), [])

    def test_candidate_keeps_other_lines_and_supports_explicit_edit(self):
        proposal, = propose_sharing(self.snapshot, self.recognition, self.mapping)
        candidate = generate_candidate(SOURCE, proposal)
        ast.parse(candidate)
        self.assertNotIn("f3_radius", candidate)
        self.assertNotIn("f5_radius", candidate)
        self.assertIn("cut_3_5_diameter = 4.0", candidate)
        self.assertEqual(candidate.count("d=self.cut_3_5_diameter,"), 2)
        self.assertIn("h=self.f5_height", candidate)
        self.assertIn(".at(1, 2, 3", candidate)
        edited = generate_candidate(SOURCE, proposal, diameter_mm=4.1)
        self.assertEqual(edited, candidate.replace("diameter = 4.0", "diameter = 4.1"))

    def test_combine_disjoint_families_and_edit_one(self):
        first, = propose_sharing(self.snapshot, self.recognition, self.mapping)
        second = {**first, "parameter": "cut_7_9_diameter", "feature_ids": [7, 9],
                  "fields": ["f7_radius", "f9_radius"]}
        declarations = "    f7_radius = 4.0\n    f9_radius = 4.0\n"
        operations = ("        f7 = Cylinder(d=self.f7_radius, h=6).at(0, 0, 0)\n"
                      "        body = body - f7\n"
                      "        f9 = Cylinder(d=self.f9_radius, h=6).at(1, 0, 0)\n"
                      "        body = body - f9\n")
        source = SOURCE.replace("    def build", declarations + "    def build")
        source = source.replace("        return body", operations + "        return body")
        candidate = generate_combined_candidate(source, [first, second])
        ast.parse(candidate)
        self.assertEqual(candidate.count("d=self.cut_3_5_diameter,"), 2)
        self.assertEqual(candidate.count("d=self.cut_7_9_diameter,"), 2)
        edited = generate_combined_candidate(source, [first, second],
                                             edits={"cut_7_9_diameter": 4.1})
        self.assertEqual(edited, candidate.replace("cut_7_9_diameter = 4.0",
                                                   "cut_7_9_diameter = 4.1"))
        with self.assertRaises(ValueError):
            generate_combined_candidate(source, [first, first])
        with self.assertRaises(ValueError):
            generate_combined_candidate(source, [first, second], edits={"unknown": 4.1})

    def test_unexpected_use_and_invalid_edit_are_rejected(self):
        proposal, = propose_sharing(self.snapshot, self.recognition, self.mapping)
        with self.assertRaises(ValueError):
            generate_candidate(SOURCE + "x = self.f3_radius\n", proposal)
        with self.assertRaises(ValueError):
            generate_candidate(SOURCE, proposal, diameter_mm=float("nan"))


SOURCE = """class Reconstructed:
    f3_radius = 4.0
    f3_height = 6.0
    f5_radius = 4.0
    f5_height = 6.0

    def build(self):
        f3 = Cylinder(d=self.f3_radius, h=self.f3_height).at(1, 2, 3)
        body = body - f3
        f5 = Cylinder(d=self.f5_radius, h=self.f5_height).at(4, 5, 6)
        body = body - f5
        return body
"""


def _fixture():
    snapshot = {
        "source": {"sha256": "source"},
        "parameters": [{"name": "bore"}],
        "features": [
            {"detail": {"id": i, "type_name": "CylinderFeature", "definition": {"operation": "cut",
             "axis": [0, 1, 0], "component": 0, "participants": ["body"]}}}
            for i in (3, 5)
        ],
    }
    recognition = {"source_sha256": "source", "groups": [{
        "kind": "CylinderFeature",
        "members": [{"feature_id": i, "operation": "cut", "warning": None}
                    for i in (3, 5)],
    }]}
    rows = []
    for i in (3, 5):
        for label, quantity, value, factor, expression in (
            ("radius", "diameter", 4.0, 2, "bore / 2"),
            ("height", "height", 6.0, 1, "6 mm"),
        ):
            rows.append({"feature_id": i, "feature_type": "CylinderFeature",
                         "field": f"f{i}_{label}", "parameter_id": f"p{i}_{label}",
                         "quantity": quantity, "native_unit": "mm",
                         "native_expression": expression, "factor": factor,
                         "native_value": value / factor, "emitted_value": value})
    return snapshot, recognition, {"scalar_fields": rows}
