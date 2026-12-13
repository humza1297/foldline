"""Helpers for hand-computed golden pages (testpages/golden/, references/golden/).

Golden pages use explicit sizes, fixed line heights and the bundled font so
their geometry can be worked out by hand. ``check`` validates an expectation
file's structure; the acceptance runner compares it with the fixtures.

Implemented in sprint 2.
"""

from __future__ import annotations

import argparse
import sys


def line_box_height(lines: int, line_height_px: float) -> float:
    """Height of a block holding ``lines`` lines with a fixed line-height."""
    # Implemented in sprint 2.
    raise NotImplementedError("sprint 2: golden helpers")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check", help="validate references/golden/*.json")
    c.add_argument("--references", default="references/golden")
    return parser


def main(argv: list[str] | None = None) -> int:
    build_parser().parse_args(argv)
    # Implemented in sprint 2.
    print("not implemented: sprint 2", file=sys.stderr)
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
