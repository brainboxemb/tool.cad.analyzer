"""Offline matrix convention and shared occurrence graph checks."""
import unittest

from cad_analyzer.assembly import inventory, native_matrix, multiply, IDENTITY


class AssemblyTests(unittest.TestCase):
    def test_native_columns_and_noncommuting_composition(self):
        rotate = native_matrix([[0, 1, 0, 0], [-1, 0, 0, 0], [0, 0, 1, 0], [30, 0, 0, 1]])
        move = native_matrix([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [10, 0, 0, 1]])
        self.assertEqual([r[3] for r in multiply(rotate, move)], [30, 10, 0, 1])

    def test_invalid_matrix(self):
        with self.assertRaises(ValueError):
            native_matrix([[1, 0, 0, 30], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])

    def test_shared_nested_occurrence(self):
        def p(id, parent, component):
            return {"id": id, "parent": parent, "component": component, "name": str(id), "grounded": False, "transform": IDENTITY}
        a, b, child = p(10, 0, 1), p(11, 0, 1), p(12, 1, 2)
        def node(id, parent, occurrences, children):
            return dict(id=id, name=str(id), parent=parent, occurrences=occurrences, children=children,
                        bodies=[], features=[], sketches=[], construction=[])
        snapshot = {"components": [node(0, None, [], [a, b]), node(1, 0, [a, b], [child]), node(2, 1, [child], [])],
                    "coverage": {"components_evidence": 3}}
        result = inventory(snapshot)
        self.assertEqual(len(result["definitions"]), 3)
        self.assertEqual(len(result["placements"]), 3)
        self.assertEqual([p["path"] for p in result["world_paths"]], [[10], [10, 12], [11], [11, 12]])
        snapshot["components"][2]["occurrences"] = []
        with self.assertRaises(ValueError):
            inventory(snapshot)
