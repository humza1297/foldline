"""Baseline numbers for the trivial predictor that defers nothing.

Implemented in sprint 2. Interface: docs/interfaces.md, "Metric definitions".
"""

from __future__ import annotations

import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fixtures", default="fixtures")
    parser.add_argument("--pages", default="testpages")
    parser.add_argument("--out", required=True, help="directory for the baseline plans")
    parser.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    _ = args
    # Implemented in sprint 2.
    print("not implemented: sprint 2", file=sys.stderr)
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
