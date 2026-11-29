"""Disposable native research trajectory; never operates on user designs."""
import argparse
import json
from pathlib import Path

from .adapters.solidcraft import capture, check_version, run_cli, write_json


def run_probe(out: Path, fixture: Path, cli: str) -> None:
    check_version(cli)
    out = out.resolve()
    steps = json.loads(fixture.read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=False)
    previous = None
    index = []
    for step in steps:
        folder = out / step["revision"]
        folder.mkdir()
        commands = folder / "edit.json"
        native = folder / "model.sc"
        write_json(commands, {"commands": step["commands"]})
        args = ["run", str(commands), "--param-check", "strict", "--save", str(native), "--quiet"]
        if previous is not None:
            args.extend(["--in", str(previous)])
        result = run_cli(cli, args)
        (folder / "edit.stdout.txt").write_text(result.stdout, encoding="utf-8")
        (folder / "edit.stderr.txt").write_text(result.stderr, encoding="utf-8")
        evidence = capture(native, folder / "capture", cli=cli,
                           features=step["features"], sketches=step["sketches"])
        index.append({"revision": step["revision"], "parent": previous.parent.name if previous else None,
                      "source_sha256": evidence["source_sha256"],
                      "request_count": evidence["request_count"],
                      "capture": step["revision"] + "/capture/capture.json"})
        write_json(out / "revisions.json", index)
        print(f"{step['revision']}: {evidence['request_count']} queries; {evidence['elapsed_seconds']} s", flush=True)
        previous = native


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fixture", type=Path, default=Path("tests/fixtures/plate/checkpoints.json"))
    parser.add_argument("--cli", default="solidcraft-cli")
    args = parser.parse_args()
    run_probe(args.out, args.fixture, args.cli)


if __name__ == "__main__":
    main()
