"""The engine command line: ``python -m foldline.cli <command> ...``.

This is the only way the acceptance runner talks to the engine. Every command,
argument, output format and exit code is defined in docs/interfaces.md; change
that document first (a protected change) before changing anything here.

Exit codes:
    0  success
    1  internal error (a bug)
    2  usage error
    3  unsupported: an explicit, deliberate "cannot answer" (never a guess)
    4  not implemented yet

All output is JSON (UTF-8, ASCII escapes) except ``tree`` (text) and
``first-response`` (raw bytes). ``--json`` is accepted everywhere for clarity.

The argument parser is scaffolding; each command handler is implemented in the
sprint named next to it.
"""

from __future__ import annotations

import argparse
import sys
import traceback
from collections.abc import Callable, Sequence

from foldline.errors import Unsupported

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_UNSUPPORTED = 3
EXIT_NOT_IMPLEMENTED = 4

BUCKET_NAMES = ("360x800", "768x1024", "1440x900")

# command name -> (sprint that implements it, help text)
COMMANDS: dict[str, tuple[int, str]] = {
    "tokenize-batch": (3, "JSONL in/out: tokenizer output in the html5lib test format"),
    "tree": (4, "print the tree of PAGE in the html5lib tree-construction format"),
    "tree-batch": (4, "JSONL in/out: tree-construction dumps"),
    "ids": (4, "element ids of PAGE in document order"),
    "css-batch": (5, "JSONL in/out: CSS parse results in the css-parsing-tests format"),
    "specificity-batch": (5, "JSONL in/out: selector specificity"),
    "select-batch": (5, "JSONL in/out: element ids matching selectors in PAGE"),
    "media-batch": (6, "JSONL in/out: media query results per bucket"),
    "style": (6, "computed styles of PAGE for a bucket"),
    "font-info": (7, "vertical metrics and table list of FONT"),
    "font-kern": (7, "all kerning pairs of FONT"),
    "font-batch": (7, "JSONL in/out: glyphs, advances, kerning and width of texts"),
    "font-metrics": (7, "glyphs, advances, kerning and width of TEXT in FONT"),
    "linebreak-batch": (8, "JSONL in/out: UAX #14 break opportunities"),
    "lines": (8, "line boxes of the text-bearing elements of PAGE"),
    "layout": (9, "border boxes plus predictable/reason per element"),
    "plan": (13, "fold plan: inline/defer/never-defer per element, cut, placeholders"),
    "first-response": (14, "the bytes of the first response"),
    "fragments": (14, "deferred fragments by id"),
    "stream": (14, "the chunks of a streamed response"),
    "cache-plan": (15, "plan through the cache, with hit/miss and dependencies"),
    "cache-list": (15, "cache entries and their dependencies"),
    "cache-check": (15, "stale and fresh cache entries"),
    "image-variants": (17, "write resized variants of an image"),
}

PAGE_COMMANDS = {
    "tree", "ids", "select-batch", "style", "lines", "layout", "plan",
    "first-response", "fragments", "stream", "cache-plan",
}
BUCKET_COMMANDS = {
    "style", "lines", "layout", "plan", "first-response", "fragments", "stream", "cache-plan",
}
FONT_COMMANDS = {"font-info", "font-kern", "font-batch", "font-metrics"}
CACHE_COMMANDS = {"cache-plan", "cache-list", "cache-check"}
RESPONSE_COMMANDS = {"first-response", "stream", "cache-plan"}


def build_parser() -> argparse.ArgumentParser:
    """The full argument parser (docs/interfaces.md, "Engine command line")."""
    parser = argparse.ArgumentParser(
        prog="foldline",
        description="foldline engine command line (see docs/interfaces.md).",
    )
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    sub.required = True
    for name, (sprint, help_text) in COMMANDS.items():
        p = sub.add_parser(name, help=f"{help_text} (sprint {sprint})", description=help_text)
        p.add_argument("--json", action="store_true", help="JSON output (the default)")
        p.add_argument("--fonts", default=None, help="font directory (default: ./fonts)")
        if name in PAGE_COMMANDS:
            p.add_argument("page", help="path to the HTML page")
        if name in BUCKET_COMMANDS:
            p.add_argument("--bucket", required=True, choices=BUCKET_NAMES)
        if name in FONT_COMMANDS:
            p.add_argument("font", help="path to a .ttf or .otf file")
        if name == "font-metrics":
            p.add_argument("text", help="text to measure")
            p.add_argument("--size", type=float, default=16.0, help="font size in px")
        if name == "css-batch":
            p.add_argument(
                "--mode",
                required=True,
                choices=(
                    "component_value_list", "one_component_value", "declaration_list",
                    "blocks_contents", "one_declaration", "one_rule", "rule_list",
                    "stylesheet", "an_plus_b",
                ),
            )
        if name in CACHE_COMMANDS:
            p.add_argument("--cache", required=True, help="cache directory")
        if name in RESPONSE_COMMANDS:
            p.add_argument("--fragment-base", default="/_foldline/local/")
            p.add_argument("--loader-src", default="/static/foldline.js")
        if name == "image-variants":
            p.add_argument("image", help="path to the source image")
            p.add_argument("--widths", default="360,768,1440")
            p.add_argument("--out", required=True, help="output directory")
    return parser


def _not_implemented(command: str) -> Callable[[argparse.Namespace], int]:
    sprint = COMMANDS[command][0]

    def handler(args: argparse.Namespace) -> int:
        # Each handler is implemented in the sprint named in COMMANDS.
        raise NotImplementedError(f"{command} (sprint {sprint})")

    return handler


HANDLERS: dict[str, Callable[[argparse.Namespace], int]] = {
    name: _not_implemented(name) for name in COMMANDS
}


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command and return its exit code."""
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:  # argparse exits 0 for --help, 2 for usage errors
        return int(exc.code or 0)
    try:
        return HANDLERS[args.command](args)
    except NotImplementedError as exc:
        print(f"not implemented: {exc}", file=sys.stderr)
        return EXIT_NOT_IMPLEMENTED
    except Unsupported as exc:
        print(f"unsupported: {exc}", file=sys.stderr)
        return EXIT_UNSUPPORTED
    except Exception:  # noqa: BLE001 - any other failure is a bug, reported as exit 1
        traceback.print_exc()
        return EXIT_ERROR


if __name__ == "__main__":
    raise SystemExit(main())
