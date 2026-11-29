import unittest
from cad_analyzer.sketch_view import frame, sketch_svg


class SketchViewTests(unittest.TestCase):
    def test_xz_sign_and_circle(self):
        detail = {"id": 1, "world_plane": {"origin":[0,0,10],"x_dir":[1,0,0],"y_dir":[0,0,-1]},
                  "points":[{"id":"a","at":[1,-2]}],
                  "curves":[{"id":"a","type":"line","start_at":[1,-2],"end_at":[3,-4]},
                            {"id":"c","type":"circle","center_at":[2,-3],"radius":1},
                            {"id":"s","type":"spline"}]}
        transform, axes = frame(detail)
        self.assertEqual(axes,("X","Z"))
        self.assertEqual(transform([1,-2]),(1,12))
        svg,note = sketch_svg(detail)
        self.assertIn("<line ",svg)
        self.assertIn("<circle ",svg)
        self.assertIn("P1",svg)
        self.assertIn("s:spline",note)

    def test_unsupported_is_not_invented(self):
        svg,note = sketch_svg({"id":1,"curves":[{"type":"arc"}]})
        self.assertIsNone(svg)
        self.assertIn("No supported",note)
