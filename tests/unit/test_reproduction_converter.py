"""Offline regression of the qualified experimental converter contract."""
import ast
import unittest

from cad_analyzer.reproduction.converter import polygon, translate, Unsupported


class ConverterTests(unittest.TestCase):
    def test_loop_uses_connectivity(self):
        points = [(0,0),(2,0),(2,1),(0,1)]
        curves = [{"id":str(i),"start":str(i),"end":str((i+1)%4),"start_at":p,
                   "end_at":points[(i+1)%4],"type":"line"} for i,p in enumerate(points)]
        sketch = {"curves":[curves[i] for i in (0,2,1,3)],"profiles":[{"curves":["0","1","2","3"],"holes":[]}]}
        self.assertEqual(polygon(sketch), points)
        curves[1]["type"] = "arc"
        with self.assertRaises(Unsupported):
            polygon(sketch)

    def test_native_cylinder_base_is_explicit_placement_anchor(self):
        points = [(0,0),(20,0),(20,10),(0,10)]
        curves = [{"id":str(i),"start":str(i),"end":str((i+1)%4),"start_at":p,
                   "end_at":points[(i+1)%4],"type":"line"} for i,p in enumerate(points)]
        def detail(i, kind, definition, inputs=()):
            return {"detail":{"id":i,"name":kind,"type_name":kind,
                              "definition":{"component":0, **definition},
                              "inputs":[{"label":label,"param":param} for label,param in inputs]}}
        snapshot = {"schema":"snapshot/0.1","document":{"units":"mm","marker":3},
                    "bodies":[{}],"components":[],
                    "sketches":[{"detail":{"id":1,"curves":curves,
                        "profiles":[{"curves":["0","1","2","3"],"holes":[]}],
                        "world_plane":{"origin":[0,0,0],"x_dir":[1,0,0],"y_dir":[0,1,0]}}}],
                    "features":[detail(1,"Sketch",{"plane":{"type":"origin","name":"XY"}}),
                        detail(2,"ExtrudeFeature",{"sketch":1,"profiles":{"type":"all"},
                               "extent":{"direction":"positive"},"operation":"new_body",
                               "body_names":["Plate"]}, [("Distance","p1")]),
                        detail(3,"CylinderFeature",{"operation":"cut","participants":["Plate"],
                               "base":[3,2,1],"axis":[1,0,0]}, [("Radius","p2"),("Height","p3")])],
                    "parameters":[{"name":"p1","value":4},{"name":"p2","value":1},{"name":"p3","value":5}]}
        source, mapping = translate(snapshot)
        root_snapshot = {**snapshot, "components": [{
            "id": 0, "sketches": ["Sketch"], "features": ["ExtrudeFeature", "CylinderFeature"],
            "children": [],
        }]}
        for entry in root_snapshot["features"]:
            entry["detail"]["definition"].pop("component")
        self.assertEqual(translate(root_snapshot), (source, mapping))
        root_snapshot["components"].append({"id": 1, "features": ["CylinderFeature"], "children": []})
        with self.assertRaisesRegex(Unsupported, "ambiguous feature component"):
            translate(root_snapshot)
        ast.parse(source)
        self.assertIn("axis=Axis.X).at(3, 2, 1, anchor=Anchor.LEFT)", source)
        self.assertEqual(mapping["mapped_feature_ids"], [1,2,3])
        radius = next(row for row in mapping["scalar_fields"] if row["field"] == "f3_radius")
        self.assertEqual(radius["parameter_id"], "p2")
        self.assertEqual(radius["native_value"], 1)
        self.assertEqual(radius["factor"], 2)
        self.assertEqual(radius["emitted_value"], 2)
        self.assertEqual(radius["quantity"], "diameter")

    def test_refuse_partial_snapshot(self):
        with self.assertRaises(Unsupported):
            translate({"schema":"unknown"})


if __name__ == "__main__":
    unittest.main()
