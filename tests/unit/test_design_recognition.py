"""Offline checks for recognition hypotheses."""
import unittest

from cad_analyzer.design_recognition import analyze, summary_lines


class RecognitionTests(unittest.TestCase):
    def test_regular_primitive_family(self):
        result = analyze(_snapshot([0, 5, 10, 15]))
        group, = result["groups"]
        run, = group["regular_runs"]
        self.assertEqual(run["count"], 4)
        self.assertEqual(run["pitch_mm"], 5)
        self.assertEqual(run["proposal"], "review_native_rectangular_pattern")
        self.assertEqual(len(group["shared_value_candidates"][0]["parameter_ids"]), 4)

    def test_varying_geometry_does_not_make_pattern(self):
        self.assertEqual(analyze(_snapshot([0, 5, 10], [2, 3, 4]))["groups"], [])

    def test_irregular_spacing_and_duplicate_placements(self):
        for xs in ([0, 5, 11], [0, 0, 0]):
            group, = analyze(_snapshot(xs))["groups"]
            self.assertEqual(group["regular_runs"], [])

    def test_intervening_history_and_warning_require_review(self):
        data = _snapshot([0, 5, 10])
        data["features"].insert(1, {"detail": {"id": 99, "type_name": "FilletFeature"}})
        run, = analyze(_complete(data))["groups"][0]["regular_runs"]
        self.assertFalse(run["contiguous_feature_history"])
        self.assertEqual(run["proposal"], "review_history_and_forge_capability")
        data = _snapshot([0, 5, 10])
        data["features"][1]["detail"]["warning"] = "empty cut"
        run, = analyze(data)["groups"][0]["regular_runs"]
        self.assertEqual(run["proposal"], "review_history_and_forge_capability")

    def test_missing_dimensions_and_different_targets(self):
        data = _snapshot([0, 5, 10])
        data["features"][0]["detail"]["inputs"].pop()
        data["features"][1]["detail"]["definition"]["targets"] = ["other"]
        result = analyze(data)
        self.assertEqual(result["groups"], [])
        self.assertEqual(len(result["skipped"]), 1)

    def test_suppression_and_seed_order(self):
        data = _snapshot([10, 5, 0])
        run, = analyze(data)["groups"][0]["regular_runs"]
        self.assertIsNone(run["forge_candidate"])
        data["features"][0]["summary"]["suppressed"] = True
        self.assertEqual(len(analyze(data)["groups"][0]["members"]), 2)

    def test_evidence_and_summary(self):
        result = analyze(_snapshot([0, 5, 10]))
        group, = result["groups"]
        self.assertEqual(group["members"][0]["evidence"], [1, 2, 3])
        self.assertIn("10", str(group["members"][2]["position"]))
        self.assertIn("3 placements along X at 5 mm", "\n".join(summary_lines(result)))

    def test_translated_profile_and_varying_slice(self):
        data = _snapshot([])
        for i, (x, w) in enumerate([(0, 2), (5, 2), (10, 2), (15, 3)]):
            points = [(x, 0), (x+w, 0), (x+w, 1), (x, 1)]
            curves = [{"id": j, "type": "line", "start_at": p,
                       "end_at": points[(j+1)%4]} for j, p in enumerate(points)]
            data["sketches"].append({"detail": {
                "id": 2*i, "curves": curves,
                "profiles": [{"curves": list(range(4)), "area_mm2": w}],
                "world_plane": {"origin": [0, 0, 0], "x_dir": [1, 0, 0],
                                "y_dir": [0, 1, 0]},
            }})
            data["features"].append({"detail": {
                "id": 2*i, "type_name": "Sketch",
            }})
            data["parameters"].append({"name": f"distance_{i}", "value": 2, "unit": "mm", "expression": "2"})
            data["features"].append({"detail": {
                "id": 2*i+1, "name": "slice", "type_name": "ExtrudeFeature",
                "inputs": [{"label": "Distance", "param": f"distance_{i}"}], "definition": {"operation": "cut", "component": "root",
                    "targets": ["body"], "profiles": {"type": "all"},
                    "sketch": 2*i, "extent": {"direction": "positive"}},
            }})
        group, = analyze(_complete(data))["groups"]
        self.assertEqual(len(group["members"]), 3)
        run, = group["regular_runs"]
        self.assertEqual(run["feature_ids"], [1, 3, 5])
        self.assertEqual(run["proposal"], "review_history_and_forge_capability")


def _snapshot(xs, radii=None):
    radii = radii or [2] * len(xs)
    features, params = [], []
    for i, (x, radius) in enumerate(zip(xs, radii)):
        name = f"radius_{i}"
        params.append({"name": name, "value": radius, "unit": "mm",
                       "expression": str(radius)})
        params.append({"name": f"height_{i}", "value": 4, "unit": "mm", "expression": "4"})
        features.append({"detail": {
            "id": i, "name": f"Cut {i}", "type_name": "CylinderFeature",
            "inputs": [{"label": "Radius", "param": name}, {"label": "Height", "param": f"height_{i}"}],
            "definition": {"operation": "cut", "component": "root",
                           "targets": ["body"], "axis": [0, 0, 1],
                           "base": [x, 0, 0]},
        }})
    return _complete({"source": {"sha256": "test"}, "parameters": params,
                     "features": features, "sketches": []})


def _complete(data):
    data.update(schema="snapshot/0.1", document={"units": "mm", "marker": len(data["features"])},
                coverage={"scope": "automatic", "parameters_evidence": 1})
    for entry in data["features"] + data["sketches"]:
        entry.setdefault("summary", {"id": entry["detail"]["id"]})
        entry["evidence"] = [2, entry["detail"]["id"]+3]
    return data


if __name__ == "__main__":
    unittest.main()
