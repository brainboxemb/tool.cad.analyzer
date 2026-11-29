"""Thin command-line entry point for the initial capture capability."""
import argparse
from pathlib import Path

from .adapters.solidcraft import capture


def main():
    parser = argparse.ArgumentParser(prog="cad-analyzer")
    sub = parser.add_subparsers(dest="action", required=True)
    cmd = sub.add_parser("capture", help="Capture read-only native inspection evidence")
    cmd.add_argument("model", type=Path)
    cmd.add_argument("--out", type=Path, required=True)
    cmd.add_argument("--cli", default="solidcraft-cli")
    cmd.add_argument("--feature", action="append", default=[])
    cmd.add_argument("--sketch", action="append", default=[])
    args = parser.parse_args()
    capture(args.model, args.out, cli=args.cli, features=args.feature, sketches=args.sketch)


if __name__ == "__main__":
    main()
