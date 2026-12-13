"""Tools for the human that need no code: overlays to open in Chrome, line
wrapping, a local streaming demo and font information. PROTECTED FILE.
"""

from __future__ import annotations

import copy
import html
import http.server
import json
import shutil
import tempfile
from pathlib import Path

from acceptance.core import BUCKETS, Context, EngineError, EngineNotImplemented
from acceptance.fontread import read_font
from acceptance.helpers import engine_json, engine_raw, fixture, fonts_args, page_path, pages
from acceptance.metrics import above_fold
from acceptance.refs import RefError, counted_elements


def _page(ctx: Context, page_id: str) -> dict:
    for p in pages(ctx, 10**9):
        if p["id"] == page_id:
            return p
    raise RefError(f"no page {page_id!r} in testpages/manifest.json")


def _out(ctx: Context, name: str) -> Path:
    d = ctx.root / "harness" / "results" / "try"
    d.mkdir(parents=True, exist_ok=True)
    return d / name


def _overlay(page_file: Path, fx: dict, boxes: list[tuple[dict, str, str]], title: str) -> str:
    vw, vh = fx["viewport"]["width"], fx["viewport"]["height"]
    doc_h = max(fx["document"]["scroll_height"], vh)
    divs = []
    for box, colour, label in boxes:
        divs.append(
            f'<div title="{html.escape(label)}" style="position:absolute;left:{box["x"]}px;'
            f'top:{box["y"]}px;width:{box["width"]}px;height:{box["height"]}px;'
            f'outline:{colour};pointer-events:auto"></div>')
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>body{{margin:0;font:13px sans-serif}} .bar{{padding:8px;background:#f4f4f4}}
.wrap{{position:relative;width:{vw}px;height:{doc_h}px;border:1px solid #999}}
iframe{{position:absolute;left:0;top:0;width:{vw}px;height:{doc_h}px;border:0;opacity:.55}}
.ov{{position:absolute;left:0;top:0;width:{vw}px;height:{doc_h}px;pointer-events:none}}</style>
</head><body><div class="bar"><b>{html.escape(title)}</b> &mdash; green: Chromium reference;
red dashed: prediction that differs; blue line: the fold ({vh}px). Hover a box for its id.</div>
<div class="wrap"><iframe src="{page_file.resolve().as_uri()}" scrolling="no"></iframe>
<div class="ov">{''.join(divs)}
<div style="position:absolute;left:0;top:{vh}px;width:{vw}px;border-top:2px solid #06f"></div>
</div></div></body></html>"""


def try_page(ctx: Context, page_id: str, bucket: str, demo_planted: bool) -> int:
    page = _page(ctx, page_id)
    fx = fixture(ctx, page_id, bucket)
    ref = {e["id"]: e for e in counted_elements(fx)}
    predicted: dict[str, dict] | None = None
    note = ""
    if demo_planted:
        els = list(ref)
        predicted = {k: copy.deepcopy(v["box"]) for k, v in ref.items()}
        a, b, c = (els[len(els) * k // 4] for k in (1, 2, 3))
        predicted[a]["height"] += 7.25
        predicted[b]["y"] += 3.5
        predicted.pop(c)
        note = f"demo: planted errors at {a}, {b}, {c}"
    else:
        try:
            out, _ = engine_json(ctx, "layout", page, bucket)
            predicted = {e["id"]: e["box"] for e in out.get("elements", []) if e.get("box")}
        except EngineNotImplemented:
            note = "engine layout not implemented yet: showing the reference only"
        except EngineError as exc:
            note = f"engine failed ({exc}): showing the reference only"
    boxes, diffs = [], []
    for eid, el in ref.items():
        boxes.append((el["box"], "1px solid #0a0", eid))
        if predicted is None:
            continue
        pb = predicted.get(eid)
        if pb is None:
            diffs.append((float("inf"), eid, "missing in the prediction"))
            continue
        d = max(abs(pb[k] - el["box"][k]) for k in ("x", "y", "width", "height"))
        if d > 0.5:
            diffs.append((d, eid, f"off by {d:.2f}px"))
            boxes.append((pb, "2px dashed #d00", f"{eid} (predicted)"))
    name = f"{page_id.replace('/', '__')}__{bucket}.html"
    path = _out(ctx, name)
    path.write_text(_overlay(page_path(ctx, page), fx, boxes, f"{page_id} {bucket}"),
                    encoding="utf-8")
    if note:
        print(note)
    if predicted is not None:
        if not diffs:
            print("SAME")
        else:
            print(f"{len(diffs)} elements differ; worst:")
            for _d, eid, what in sorted(diffs, reverse=True)[:10]:
                print(f"  {eid}: {what}")
    print(f"open in Chrome: {path.resolve().as_uri()}")
    return 0


def try_plan(ctx: Context, page_id: str, bucket: str) -> int:
    page = _page(ctx, page_id)
    fx = fixture(ctx, page_id, bucket)
    vh = fx["viewport"]["height"]
    out, _ = engine_json(ctx, "plan", page, bucket)
    decisions = {e["id"]: e for e in out.get("elements", [])}
    boxes, false_def = [], 0
    colours = {"inline": "1px solid #0a0", "defer": "2px solid #f80",
               "never-defer": "2px solid #90c"}
    for el in counted_elements(fx):
        e = decisions.get(el["id"], {})
        d = e.get("decision", "missing")
        colour = colours.get(d, "2px solid #000")
        if d == "defer" and above_fold(el["box"], vh):
            colour, false_def = "3px solid #d00", false_def + 1
        label = f"{el['id']}: {d}" + (f" placeholder {e['placeholder']['height']}px"
                                      if e.get("placeholder") else "")
        boxes.append((el["box"], colour, label))
    path = _out(ctx, f"plan__{page_id.replace('/', '__')}__{bucket}.html")
    doc = _overlay(page_path(ctx, page), fx, boxes, f"plan {page_id} {bucket}").replace(
        "green: Chromium reference;\nred dashed: prediction that differs;",
        "green: inline; orange: deferred; purple: never-defer; thick red: FALSE DEFERRAL;")
    path.write_text(doc, encoding="utf-8")
    print(f"cut at {out.get('cut')}px; false deferrals: {false_def}")
    print(f"open in Chrome: {path.resolve().as_uri()}")
    return 0


def try_text(ctx: Context, text: str, width: str, size: float) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "text.html"
        page.write_text(f'<!DOCTYPE html><html><head><meta charset="utf-8"></head><body '
                        f'style="margin:0"><p id="t" style="margin:0;width:{float(width)}px;'
                        f'font-size:{size}px">{html.escape(text)}</p></body></html>',
                        encoding="utf-8")
        out = ctx.engine().json(["lines", str(page), *fonts_args(ctx), "--bucket", "1440x900",
                                 "--json"])
    for el in out.get("elements", []):
        for i, line in enumerate(el.get("lines", []), 1):
            txt = "".join(r.get("text", "") for r in line.get("runs", []))
            print(f"line {i:>2} ({line.get('width', 0):7.2f}px): {txt}")
    return 0


def try_stream(ctx: Context, page_id: str, bucket: str) -> int:
    page = _page(ctx, page_id)
    tmp = Path(tempfile.mkdtemp(prefix="foldline-stream-"))
    root = tmp / "testpages"
    shutil.copytree(ctx.path("testpages"), root)
    shutil.copy(ctx.path("src") / "foldline" / "static" / "foldline.js", root / "foldline.js")
    target = (root / page["file"]).parent
    first = engine_raw(ctx, "first-response", page, bucket,
                       ("--fragment-base", "__frag__/", "--loader-src", "/foldline.js"))
    frags, _ = engine_json(ctx, "fragments", page, bucket)
    (target / "__frag__").mkdir(exist_ok=True)
    for fid, content in (frags.get("fragments") or {}).items():
        (target / "__frag__" / fid).write_text(str(content), encoding="utf-8")
    (target / "__foldline_try__.html").write_bytes(first)
    url_path = (Path(page["file"]).parent / "__foldline_try__.html").as_posix()
    handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=str(root), **k)  # noqa: E731
    server = http.server.ThreadingHTTPServer(("localhost", 8765), handler)
    print(f"open in Chrome: http://localhost:8765/{url_path}")
    print(f"use DevTools' device toolbar at {bucket}; press Ctrl+C here to stop")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


def font_info(path: str) -> int:
    t = read_font(Path(path).read_bytes())
    print(json.dumps({"tables": t.tables, "units_per_em": t.units_per_em,
                      "num_glyphs": t.num_glyphs, "mapped_code_points": len(t.cmap),
                      "hhea": t.hhea, "os2": t.os2, "kern_pairs": len(t.kern),
                      "kern": t.kern_note, "has_GPOS": "GPOS" in t.tables,
                      "has_GSUB": "GSUB" in t.tables}, indent=1))
    return 0


def dispatch(ctx: Context, command: str, args: list[str], opts) -> int:
    try:
        if command == "font-info" and len(args) == 1:
            return font_info(args[0])
        if command == "try-text" and len(args) == 2:
            return try_text(ctx, args[0], args[1], opts.size)
        if len(args) != 2 or args[1] not in BUCKETS:
            print(f"usage: {command} PAGE BUCKET   (bucket: {', '.join(BUCKETS)})")
            return 2
        if command == "try-page":
            return try_page(ctx, args[0], args[1], opts.demo_planted)
        if command == "try-plan":
            return try_plan(ctx, args[0], args[1])
        if command == "try-stream":
            return try_stream(ctx, args[0], args[1])
    except (RefError, EngineError) as exc:
        print(f"cannot do that yet: {exc}")
        return 1
    print(f"unknown command {command}")
    return 2
