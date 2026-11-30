"""Offline tests for repository runtime selection."""
from pathlib import Path
import tempfile
import unittest

from runtime import load_runtime


class RuntimeTests(unittest.TestCase):
    def test_exact_repository_runtime(self):
        config = load_runtime(Path(__file__).resolve().parents[2])
        self.assertIn("image", config)
        self.assertIn("version", config)

    def test_moving_image_and_invalid_version_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "runtime.yml"
            for image, version in (
                ("ghcr.io/brainboxemb/cad-solidcraft:latest", "0.50.0"),
                ("ghcr.io/brainboxemb/cad-solidcraft:v0.3.8", "latest"),
            ):
                with self.subTest(image=image, version=version):
                    path.write_text(f'solidcraft:\n  image: {image}\n  version: "{version}"\n',
                                    encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_runtime(root)


if __name__ == "__main__":
    unittest.main()
