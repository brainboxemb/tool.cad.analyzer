"""Profile compaction must preserve measured geometry and refuse unsupported runs."""
import ast
import math
import unittest

from cad_analyzer.reproduction.converter import translate
from cad_analyzer.reproduction.profile_series import compact_profiles, compact_mirrors


class ProfileSeriesTests(unittest.TestCase):
    def test_linear_arc_stack_is_compacted(self):
        snapshot = _snapshot()
        source, mapping = translate(snapshot)
        candidate, evidence = compact_profiles(source, snapshot, mapping)
        ast.parse(candidate)
        self.assertEqual(len(evidence), 1)
        series = evidence[0]
        self.assertEqual(series["sketch_ids"], [3, 5, 7, 9])
        self.assertEqual(series["extrude_ids"], [4, 6, 8, 10])
        self.assertEqual(series["count"], 4)
        self.assertEqual(series["offset_step_mm"], 0.25)
        self.assertLessEqual(series["maximum_fit_residual_mm"], 1e-10)
        self.assertEqual(series["status"], "unverified_candidate")
        self.assertIn("for slice_index in range(4):", candidate)
        self.assertIn("'section ' + str(slice_index + 1)", candidate)
        self.assertIn("profile.arc_through_to", candidate)
        self.assertNotIn("self.f3_offset", candidate)
        self.assertNotIn("self.f10_distance", candidate)
        self.assertIn("body = body + section.extrude(0.3, sym=False)", candidate)
        self.assertLess(len(candidate.splitlines()), len(source.splitlines()))

    def test_non_affine_intermediate_profile_is_rejected(self):
        snapshot = _snapshot(radii=(1.0, 1.1, 1.24, 1.3))
        source, mapping = translate(snapshot)
        self.assertEqual(compact_profiles(source, snapshot, mapping), (source, []))

    def test_warning_or_nonconsecutive_history_prevents_rewrite(self):
        snapshot = _snapshot()
        source, mapping = translate(snapshot)
        snapshot["features"][5]["summary"] = {"warning": "review required"}
        self.assertEqual(compact_profiles(source, snapshot, mapping), (source, []))

    def test_changed_source_or_reused_field_is_not_rewritten(self):
        snapshot = _snapshot()
        source, mapping = translate(snapshot)
        modified = source.replace("body = body + s3.extrude", "body = body - s3.extrude")
        self.assertEqual(compact_profiles(modified, snapshot, mapping), (modified, []))
        modified = source.replace("        return body", "        x = self.f3_offset\n        return body")
        self.assertEqual(compact_profiles(modified, snapshot, mapping), (modified, []))

    def test_no_shape_change_is_not_progressive_profile_series(self):
        snapshot = _snapshot(radii=(1.0, 1.0, 1.0, 1.0))
        source, mapping = translate(snapshot)
        self.assertEqual(compact_profiles(source, snapshot, mapping), (source, []))

    def test_unrelated_sketch_names_are_preserved(self):
        snapshot = _snapshot()
        for index, name in zip((2, 4, 6, 8), ("alpha", "beta", "gamma", "delta")):
            snapshot["features"][index]["detail"]["name"] = name
        source, mapping = translate(snapshot)
        candidate, evidence = compact_profiles(source, snapshot, mapping)
        self.assertEqual(len(evidence), 1)
        self.assertIn("('alpha', 'beta', 'gamma', 'delta')[slice_index]", candidate)


class MirroredProfileTests(unittest.TestCase):
    def test_reflections_reuse_seed_with_original_offsets_and_distances(self):
        for through in (True, False):
            with self.subTest(through=through):
                snapshot = _mirrored_snapshot(through=through)
                source, mapping = translate(snapshot)
                candidate, evidence = compact_mirrors(source, snapshot, mapping)
                ast.parse(candidate)
                run, = evidence
                self.assertEqual(run["sign_transforms"], [[1,1], [1,-1], [-1,1], [-1,-1]])
                self.assertEqual(run["sketch_ids"], [3,5,7,9])
                self.assertLessEqual(run["maximum_match_residual_mm"], 1e-10)
                self.assertIn("for mirror_index, (sx, sy, offset, distance)", candidate)
                self.assertIn("self.f3_offset, self.f4_distance", candidate)
                self.assertIn("self.f9_offset, self.f10_distance", candidate)
                self.assertIn("profile.arc_through_to" if through else "clockwise=sx != sy", candidate)
                self.assertLess(len(candidate.splitlines()), len(source.splitlines()))

    def test_nonmatching_center_or_unrelated_offset_prevents_complete_family(self):
        snapshot = _mirrored_snapshot()
        for row in snapshot["sketches"][2]["detail"]["curves"]:
            for key in ("start_at", "end_at", "center_at"):
                if key in row:
                    row[key][0] += 0.125
        snapshot["sketches"][2]["detail"]["points"][0]["at"][0] += 0.125
        source, mapping = translate(snapshot)
        self.assertEqual(compact_mirrors(source, snapshot, mapping), (source, []))

    def test_ambiguous_axis_symmetry_is_not_inferred(self):
        snapshot = _mirrored_snapshot(center_x=0.0)
        source, mapping = translate(snapshot)
        self.assertEqual(compact_mirrors(source, snapshot, mapping), (source, []))

    def test_reused_sketch_handle_prevents_rewrite(self):
        snapshot = _mirrored_snapshot()
        source, mapping = translate(snapshot)
        source = source.replace("        return body", "        x = s3\n        return body")
        self.assertEqual(compact_mirrors(source, snapshot, mapping), (source, []))


def _snapshot(radii=(1.0, 1.1, 1.2, 1.3)):
    snapshot = {
        "schema": "snapshot/0.1",
        "source": {"sha256": "fixture"},
        "document": {"units": "mm", "marker": 10},
        "bodies": [{}],
        "components": [],
        "features": [],
        "sketches": [],
        "parameters": [],
    }

    def feature(ident, kind, definition, inputs, name):
        snapshot["features"].append({
            "detail": {"id": ident, "type_name": kind, "name": name,
                       "definition": {"component": 0, **definition},
                       "inputs": [{"label": label, "param": param} for label, param in inputs]},
        })

    def parameter(name, value):
        snapshot["parameters"].append({"name": name, "value": value,
                                       "unit": "mm", "expression": str(value)})

    points = [(0, 0), (10, 0), (10, 10), (0, 10)]
    snapshot["sketches"].append({"detail": {
        "id": 1,
        "curves": [{"id": str(i), "type": "line", "start": str(i),
                    "end": str((i+1) % 4), "start_at": p, "end_at": points[(i+1) % 4]}
                   for i, p in enumerate(points)],
        "profiles": [{"curves": ["0", "1", "2", "3"], "holes": []}],
        "world_plane": {"origin": [0, 0, 0], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]},
    }})
    feature(1, "Sketch", {"plane": {"type": "origin", "name": "XY"}}, [], "base")
    feature(2, "ExtrudeFeature", {"sketch": 1, "profiles": {"type": "all"},
            "extent": {"direction": "positive"}, "operation": "new_body",
            "body_names": ["body"]}, [("Distance", "base_height")], "base body")
    parameter("base_height", 1.0)

    for index, radius in enumerate(radii):
        sid = 3 + 2 * index
        eid = sid + 1
        offset = 0.9 + index * 0.25
        snapshot["sketches"].append({"detail": {
            "id": sid,
            "curves": [
                {"id": "a", "type": "arc", "start_at": [radius, 0],
                 "end_at": [-radius, 0], "center_at": [0, 0], "radius": radius},
                {"id": "l", "type": "line", "start_at": [-radius, 0],
                 "end_at": [radius, 0]},
            ],
            "profiles": [{"curves": ["a", "l"], "area_mm2": math.pi * radius ** 2 / 2,
                          "holes": []}],
            "points": [{"at": [0, radius], "fixed": True}],
            "constraints": [{"type": "point_on_curve", "c": 0, "p": 0}],
            "world_plane": {"origin": [0, 0, offset], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]},
        }})
        offset_param, distance_param = f"offset_{sid}", f"distance_{eid}"
        feature(sid, "Sketch", {"plane": {"type": "offset",
                "base": {"type": "origin", "name": "XY"}}},
                [("Offset", offset_param)], f"section {index+1}")
        feature(eid, "ExtrudeFeature", {"sketch": sid, "profiles": {"type": "all"},
                "extent": {"direction": "positive"}, "operation": "join",
                "participants": ["body"]}, [("Distance", distance_param)], f"join {index+1}")
        parameter(offset_param, offset)
        parameter(distance_param, 0.3)
    return snapshot


def _mirrored_snapshot(through=True, center_x=2.0):
    snapshot = _snapshot(radii=(1.0, 1.0, 1.0, 1.0))
    for index, (sx, sy) in enumerate(((1,1), (1,-1), (-1,1), (-1,-1))):
        detail = snapshot["sketches"][index+1]["detail"]
        def transform(point):
            return [sx * (point[0] + center_x), sy * (point[1] + 3.0)]
        for row in detail["curves"]:
            for key in ("start_at", "end_at", "center_at"):
                if key in row:
                    row[key] = transform(row[key])
            if row["type"] == "arc" and sx != sy:
                row["start_at"], row["end_at"] = row["end_at"], row["start_at"]
        if through:
            detail["points"][0]["at"] = transform(detail["points"][0]["at"])
        else:
            detail["points"] = []
            detail["constraints"] = []
        detail["world_plane"]["origin"] = [0,0,0.9]
        next(p for p in snapshot["parameters"] if p["name"] == f"offset_{3+2*index}")["value"] = 0.9
    return snapshot
