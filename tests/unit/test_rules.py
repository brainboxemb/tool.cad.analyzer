"""Synthetic negative/positive tests of the narrow pattern rule."""
import unittest

from cad_analyzer.rules import repeated_cut_hints
from cad_analyzer.patterns import observations


class RuleTests(unittest.TestCase):
    def test_equal_row(self):
        hint, = repeated_cut_hints(_snapshot())
        self.assertEqual(hint["facts"]["count"], 3)
        self.assertAlmostEqual(hint["facts"]["spacing_mm"], 16)

    def test_unequal_row_and_noncollinear(self):
        for centers in (((-16, 0), (0, 0), (17, 0)), ((-16, 0), (0, 1), (16, 0)), ((-16, 0), (0, 0), (0, 0))):
            self.assertEqual(repeated_cut_hints(_snapshot(centers)), [])

    def test_rotated_row(self):
        hint, = repeated_cut_hints(_snapshot(((0, -16), (0, 0), (0, 16))))
        self.assertEqual(hint["facts"]["direction_sketch"], [0, 1])

    def test_incomplete_or_different_features(self):
        for change in ("suppressed", "unknown", "different_radius", "different_target", "different_plane", "intervening"):
            s = _snapshot()
            if change == "suppressed":
                s["features"][3]["summary"]["suppressed"] = True
            elif change == "unknown":
                s["sketches"][1]["detail"] = None
            elif change == "different_radius":
                s["sketches"][1]["detail"]["curves"][0]["radius"] = 3
            elif change == "different_target":
                s["features"][3]["detail"]["definition"]["targets"] = ["Other"]
            elif change == "different_plane":
                s["sketches"][1]["detail"]["world_plane"]["origin"][2] = 4
            else:
                s["features"].insert(4, {"summary": {"id": 99}, "detail": None, "evidence": [0]})
            with self.subTest(change=change):
                self.assertEqual(repeated_cut_hints(s), [])

    def test_native_pattern_observation_does_not_infer_missing_definition(self):
        data = {"features": [{"summary": {"id": 5, "name": "Pattern", "type": "RectangularPatternFeature"}, "detail": None, "evidence": [1]}], "sketches": []}
        row, = observations(data)
        self.assertIsNone(row["definition"])
        self.assertEqual(row["kind"], "native_rectangular_feature_pattern")


def _snapshot(centers=((-16, 0), (0, 0), (16, 0))):
    features, sketches = [], []
    for i, center in enumerate(centers):
        sid = 2 * i + 1
        features.append({"summary": {"id": sid}, "detail": None, "evidence": [0]})
        sketches.append({"summary": {"id": sid}, "evidence": [0, sid],
                         "detail": {"status": "solved", "links": [], "wires": [],
                                    "curves": [{"type": "circle", "center_at": list(center), "radius": 4}],
                                    "world_plane": {"origin": [0, 0, 0], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}}})
        features.append({"summary": {"id": sid + 1}, "evidence": [0, sid + 1],
                         "detail": {"type": "extrude", "definition": {"operation": "cut", "sketch": sid,
                                    "extent": {"through_all": True}, "profiles": {"type": "all"}, "targets": ["Plate"]}}})
    return {"features": features, "sketches": sketches}
