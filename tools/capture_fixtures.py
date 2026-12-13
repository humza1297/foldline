"""Capture frozen Chromium reference fixtures. RUN ONLINE, BEFORE THE SESSIONS.

    Playwright drives headless Chromium on Linux with fontconfig restricted to
    fonts/ (so Chromium and the engine use the same font). For every page in
    testpages/manifest.json and every bucket it records each element's border
    box and computed style, plus layout-shift and largest-contentful-paint
    entries from PerformanceObserver, and writes fixtures/<page-id>/<bucket>.json.

    This is tooling, not the engine: it may import playwright. Tests and the
    acceptance runner never run it. Re-capturing invalidates the frozen
    references and needs a human decision (docs/workflow.md).

Implemented in sprint 0. Interface: docs/interfaces.md, "Fixture schema".
"""

from __future__ import annotations

import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pages", default="testpages", help="test page directory")
    parser.add_argument("--out", default="fixtures", help="fixture output directory")
    parser.add_argument("--fonts", default="fonts", help="the only fonts Chromium may use")
    parser.add_argument("--page", action="append", help="capture only this page id")
    parser.add_argument("--bucket", action="append", choices=("360x800", "768x1024", "1440x900"))
    parser.add_argument("--check-determinism", action="store_true",
                        help="capture twice and print DETERMINISTIC or the differences")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    _ = args
    # Implemented in sprint 0.
    print("not implemented: sprint 0", file=sys.stderr)
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
