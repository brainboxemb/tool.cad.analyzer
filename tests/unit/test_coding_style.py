"""Enforce the shared public-first definition order in maintained Python.

Only module/class definition order is checked, not nested functions or
alphabetical ordering. Definition-time exceptions must be explicit.
"""
import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]


class CodingStyleTests(unittest.TestCase):
    def test_public_definitions_precede_private_details(self):
        for directory in ("src", "modules", "tests", "examples"):
            for path in sorted((ROOT / directory).rglob("*.py")):
                if "__pycache__" in path.parts:
                    continue
                source = path.read_text(encoding="utf-8")
                tree = ast.parse(source, filename=str(path))
                with self.subTest(path=path.relative_to(ROOT)):
                    self._check_scope(tree.body, source, path)
                    for node in ast.walk(tree):
                        if isinstance(node, ast.ClassDef):
                            self._check_scope(node.body, source, path)

    def _check_scope(self, body, source, path):
        lines = source.splitlines()
        private = None
        for node in body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if node.name.startswith("__") and node.name.endswith("__"):
                continue
            if node.name.startswith("_"):
                if "# stepdown: definition-time" not in lines[node.lineno - 1]:
                    private = node
            else:
                self.assertIsNone(
                    private,
                    f"{path.relative_to(ROOT)}:{node.lineno}: {node.name} follows "
                    f"private {private.name if private else ''}",
                )


if __name__ == "__main__":
    unittest.main()
