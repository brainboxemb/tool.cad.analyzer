"""Protect the domain/presentation boundary and existing consumer imports."""
import ast
from pathlib import Path
import unittest

from cad_analyzer import assembly, construction, design_context, design_recognition
from cad_analyzer import downloads, patterns, rules, sketch_view
from cad_analyzer.analysis import assembly as assembly_owner
from cad_analyzer.analysis import patterns as patterns_owner
from cad_analyzer.analysis import recognition, rules as rules_owner
from cad_analyzer.reporting import construction as construction_owner
from cad_analyzer.reporting import context, downloads as downloads_owner
from cad_analyzer.reporting import sketch_view as sketch_view_owner


class OwnershipTests(unittest.TestCase):
    def test_existing_imports_reference_actual_owners(self):
        for old, owner, name in (
            (assembly, assembly_owner, "inventory"),
            (patterns, patterns_owner, "observations"),
            (rules, rules_owner, "repeated_cut_hints"),
            (design_recognition, recognition, "analyze"),
            (construction, construction_owner, "construction_outline"),
            (design_context, context, "render_context"),
            (sketch_view, sketch_view_owner, "write_sketches"),
            (downloads, downloads_owner, "package_analysis"),
        ):
            with self.subTest(name=name):
                self.assertIs(getattr(old, name), getattr(owner, name))

    def test_analysis_has_no_presentation_or_native_execution_imports(self):
        root = Path(recognition.__file__).parent
        for path in root.glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    modules = [node.module or ""]
                    if not node.module:
                        modules.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.Import):
                    modules = [alias.name for alias in node.names]
                else:
                    continue
                for module in modules:
                    self.assertFalse(
                        set(module.split(".")) & {"reporting", "pages", "adapters", "subprocess"},
                        f"{path.name}: {module}",
                    )


if __name__ == "__main__":
    unittest.main()
