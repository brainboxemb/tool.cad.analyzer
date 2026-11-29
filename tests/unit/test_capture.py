"""Offline contracts for the read-only request builder and capture evidence."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from cad_analyzer.adapters.solidcraft import capture, inspection_requests


class CaptureTests(unittest.TestCase):
    def test_only_read_only_commands(self):
        requests = inspection_requests(["Cut"], ["Hole"])
        self.assertEqual([x["command"] for x in requests],
                         ["document.revision", "document.inspect", "parameters.list", "component.list",
                          "timeline.inspect", "sketch.inspect"])
        self.assertEqual(requests[-2]["params"], {"feature": "Cut"})

    def test_single_batch_and_raw_evidence(self):
        with tempfile.TemporaryDirectory() as root:
            model = Path(root) / "plate.sc"
            model.write_bytes(b"fixture")
            out = Path(root) / "capture"
            raw = '[{}, {}, {}, {}]\n'
            def fake_run(cli, args, **kwargs):
                if args == ["--version"]:
                    return subprocess.CompletedProcess(args, 0, "solidcraft-cli 0.50.0", "")
                Path(args[args.index("--json-out") + 1]).write_text(raw)
                return subprocess.CompletedProcess(args, 0, "", "")
            with patch("cad_analyzer.adapters.solidcraft.run_cli", side_effect=fake_run) as run:
                manifest = capture(model, out, features=[], sketches=[])
                self.assertEqual(run.call_count, 2)
            self.assertEqual((out / "responses.json").read_text(), raw)
            self.assertEqual(manifest["request_count"], 4)
            self.assertTrue(manifest["source_unchanged"])
            self.assertEqual(json.loads((out / "capture.json").read_text()), manifest)
            with patch("cad_analyzer.adapters.solidcraft.check_version", return_value="0.50.0"):
                with self.assertRaises(FileExistsError):
                    capture(model, out)

    def test_wrong_version_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            model = Path(root) / "plate.sc"
            model.write_bytes(b"fixture")
            with patch("cad_analyzer.adapters.solidcraft.run_cli",
                       return_value=subprocess.CompletedProcess([], 0, "0.49.0", "")):
                with self.assertRaises(ValueError):
                    capture(model, Path(root) / "capture")

    def test_auto_inventory_uses_ids_and_two_batches(self):
        with tempfile.TemporaryDirectory() as root:
            model = Path(root) / "plate.sc"
            model.write_bytes(b"fixture")
            out = Path(root) / "capture"
            def fake_run(cli, args, **kwargs):
                if args == ["--version"]:
                    return subprocess.CompletedProcess(args, 0, "solidcraft-cli 0.50.0", "")
                reqs = json.loads(Path(args[1]).read_text())["commands"]
                if reqs[0]["command"] == "document.revision":
                    rows = [{}, {"timeline": [{"id": 1, "name": "same"}, {"id": 2, "name": "same"}],
                                 "sketches": [{"id": 1, "name": "same"}]}, {}, {}]
                else:
                    self.assertEqual(reqs, [
                        {"command": "timeline.inspect", "params": {"feature": 1}},
                        {"command": "timeline.inspect", "params": {"feature": 2}},
                        {"command": "sketch.inspect", "params": {"sketch": 1}}])
                    rows = [{"id": 1}, {"id": 2}, {"id": 1}]
                Path(args[args.index("--json-out") + 1]).write_text(json.dumps(rows))
                return subprocess.CompletedProcess(args, 0, "", "")
            with patch("cad_analyzer.adapters.solidcraft.run_cli", side_effect=fake_run) as run:
                manifest = capture(model, out)
            self.assertEqual(run.call_count, 3)
            self.assertEqual(manifest["inspection_runtime_starts"], 2)
            self.assertEqual(manifest["request_count"], 7)
            self.assertEqual(manifest["scope"], "automatic")
            self.assertEqual(manifest["batches"][1]["responses"], "detail-responses.json")

    def test_empty_auto_inventory_needs_one_batch(self):
        with tempfile.TemporaryDirectory() as root:
            model = Path(root) / "empty.sc"
            model.write_bytes(b"fixture")
            def fake_run(cli, args, **kwargs):
                if args == ["--version"]:
                    return subprocess.CompletedProcess(args, 0, "solidcraft-cli 0.50.0", "")
                Path(args[args.index("--json-out") + 1]).write_text('[{}, {"timeline": [], "sketches": []}, {}, {}]')
                return subprocess.CompletedProcess(args, 0, "", "")
            with patch("cad_analyzer.adapters.solidcraft.run_cli", side_effect=fake_run) as run:
                manifest = capture(model, Path(root) / "capture")
            self.assertEqual(run.call_count, 2)
            self.assertEqual(manifest["inspection_runtime_starts"], 1)
