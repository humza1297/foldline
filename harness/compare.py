"""Reference harness: validate fixtures, compare boxes, fold agreement and height error.

    Subcommands: validate FIXTURES_DIR; boxes --fixtures --layouts; fold --fixtures
    --plans. Numbers must agree with the acceptance runner's own computation.

Implemented in sprint 1. Interface: docs/interfaces.md, "Harness command line".
"""

from __future__ import annotations

import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    v = sub.add_parser("validate", help="validate every fixture file")
    v.add_argument("fixtures")
    v.add_argument("--json", action="store_true")
    b = sub.add_parser("boxes", help="compare predicted boxes with fixtures")
    b.add_argument("--fixtures", required=True)
    b.add_argument("--layouts", required=True)
    b.add_argument("--tolerance", type=float, default=0.5)
    b.add_argument("--json", action="store_true")
    fo = sub.add_parser("fold", help="fold agreement, false deferrals, height error")
    fo.add_argument("--fixtures", required=True)
    fo.add_argument("--plans", required=True)
    fo.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    _ = args
    # Implemented in sprint 1.
    print("not implemented: sprint 1", file=sys.stderr)
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
