"""A stand-in engine for the runner's self-tests (tests/test_acceptance.py). It is NOT foldline.

It answers a few engine commands from the runner's own references, so the self-tests can show
that each kind of check passes a correct engine and fails a broken one.

Environment:
  FOLDLINE_STANDIN_MODE     good | broken | crash | not-implemented | garbage
  FOLDLINE_STANDIN_ANSWERS  JSON file {command: {item_key: answer}} for batch commands, where
                            item_key is json.dumps(item, sort_keys=True)
  FOLDLINE_STANDIN_DATA     folder with specificity.json, selectors.json and media.json
  FOLDLINE_STANDIN_ROOT     folder with testpages/ and fixtures/ (for 'plan')

PROTECTED FILE.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from acceptance.fontread import read_font  # noqa: E402
from acceptance.helpers import oracle_plan  # noqa: E402
from acceptance.metrics import above_fold  # noqa: E402
from acceptance.refs import counted_elements, load_fixture  # noqa: E402

MODE = os.environ.get("FOLDLINE_STANDIN_MODE", "good")
BROKEN = MODE == "broken"


def key(item) -> str:
    return json.dumps(item, sort_keys=True)


def batch(answer) -> int:
    items = [json.loads(line) for line in sys.stdin.read().splitlines() if line.strip()]
    for i, item in enumerate(items):
        out = answer(item)
        if BROKEN and i == len(items) // 2:
            out = {"broken": True}
        sys.stdout.write(json.dumps(out, ensure_ascii=True) + "\n")
    return 0


def table(name: str, field: str, value: str):
    rows = json.loads((Path(os.environ["FOLDLINE_STANDIN_DATA"]) / name).read_text("utf-8"))
    return {r[field]: r for r in rows}, value


def font_info(path: str) -> dict:
    t = read_font(Path(path).read_bytes())
    adv = list(t.advances)
    if BROKEN and adv:
        adv[-1] += 1
    return {"units_per_em": t.units_per_em, "num_glyphs": t.num_glyphs,
            "hhea": {k: t.hhea[k] for k in ("ascender", "descender", "line_gap")},
            "os2": t.os2, "tables": t.tables, "advances": adv}


def measure(t, text: str, size: float) -> dict:
    gids = [t.glyph(ord(c)) for c in text]
    return {"glyphs": gids, "advances": [t.advance(g) for g in gids],
            "kerning": [t.kern.get((a, b), 0) for a, b in zip(gids, gids[1:])],
            "width": t.width_px(text, size)}


def plan(page: str, bucket: str) -> dict:
    root = Path(os.environ["FOLDLINE_STANDIN_ROOT"])
    rel = Path(page).resolve().relative_to((root / "testpages").resolve())
    page_id = rel.with_suffix("").as_posix()
    fx = load_fixture(root / "fixtures", page_id, bucket)
    flips: tuple[str, ...] = ()
    if BROKEN:  # defer one element that is above the fold: a false deferral
        vh = fx["viewport"]["height"]
        flips = tuple(e["id"] for e in counted_elements(fx)
                      if above_fold(e["box"], vh) and e["id"].count("/") >= 2)[:1]
    return oracle_plan(fx, flips)


def main(argv: list[str]) -> int:
    if MODE == "crash":
        print("Traceback: stand-in crash", file=sys.stderr)
        return 1
    if MODE == "not-implemented":
        print(f"not implemented: {argv[0] if argv else '?'}", file=sys.stderr)
        return 4
    if MODE == "garbage":
        sys.stdout.write("this is not JSON\n")
        return 0
    cmd, args = argv[0], argv[1:]
    if cmd == "tokenize-batch":
        answers = json.loads(Path(os.environ["FOLDLINE_STANDIN_ANSWERS"]).read_text("utf-8"))
        return batch(lambda item: answers[cmd].get(key(item), {"output": None}))
    if cmd == "specificity-batch":
        rows, _ = table("specificity.json", "selector", "")
        return batch(lambda item: {"specificity": rows[item["selector"]]["specificity"]})
    if cmd == "select-batch":
        rows, _ = table("selectors.json", "selector", "")
        return batch(lambda item: {"ids": rows[item["selector"]]["ids"]})
    if cmd == "media-batch":
        rows, _ = table("media.json", "query", "")
        return batch(lambda item: rows[item["query"]]["expected"])
    if cmd == "font-info":
        print(json.dumps(font_info(args[0])))
        return 0
    if cmd == "font-kern":
        t = read_font(Path(args[0]).read_bytes())
        pairs = [[a, b, v] for (a, b), v in sorted(t.kern.items())]
        if BROKEN and pairs:
            pairs[0][2] += 1
        print(json.dumps({"pairs": pairs}))
        return 0
    if cmd == "font-batch":
        t = read_font(Path(args[0]).read_bytes())
        return batch(lambda item: measure(t, item["text"], item["size"]))
    if cmd == "plan":
        bucket = args[args.index("--bucket") + 1]
        print(json.dumps(plan(args[0], bucket)))
        return 0
    print(f"not implemented: {cmd}", file=sys.stderr)
    return 4


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
