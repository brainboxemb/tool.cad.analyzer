"""Thin command-line entry point for the initial capture capability."""
import argparse
from pathlib import Path

from .adapters.solidcraft import capture
from .reporting import report, trajectory
from .project import build_project


def main():
    parser = argparse.ArgumentParser(prog="cad-analyzer")
    sub = parser.add_subparsers(dest="action", required=True)
    cmd = sub.add_parser("capture", help="Capture read-only native inspection evidence")
    cmd.add_argument("model", type=Path)
    cmd.add_argument("--out", type=Path, required=True)
    cmd.add_argument("--cli", default="solidcraft-cli")
    cmd.add_argument("--feature", action="append", default=None)
    cmd.add_argument("--sketch", action="append", default=None)
    cmd.add_argument("--summary-only", action="store_true", help="Capture inventory without detailed queries")
    for action, help_text in (("report", "Analyze one capture offline"), ("trajectory", "Compare ordered checkpoints offline")):
        p = sub.add_parser(action, help=help_text)
        p.add_argument("input", type=Path)
        p.add_argument("--out", type=Path, required=True)
    build = sub.add_parser("build", help="Build a saved-design project into Hugo source")
    build.add_argument("project", type=Path)
    build.add_argument("--out", type=Path, required=True)
    build.add_argument("--cli", default="solidcraft-cli")
    build.add_argument("--title", default="CAD Analysis")
    build.add_argument("--source-ref")
    build.add_argument("--step-previews", action="append", default=[], metavar="OWNER")
    build.add_argument("--forge-reproduction", action="append", default=[], metavar="OWNER")
    args = parser.parse_args()
    if args.action == "capture":
        if args.summary_only and (args.feature or args.sketch):
            parser.error("--summary-only cannot be combined with detail selectors")
        capture(args.model, args.out, cli=args.cli,
                features=[] if args.summary_only else args.feature,
                sketches=[] if args.summary_only else args.sketch)
    elif args.action == "report":
        report(args.input, args.out)
    elif args.action == "trajectory":
        trajectory(args.input, args.out)
    else:
        build_project(args.project, args.out, cli=args.cli, title=args.title, source_ref=args.source_ref, step_previews=args.step_previews,
                      forge_reproduction=args.forge_reproduction)


if __name__ == "__main__":
    main()
