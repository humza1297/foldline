"""Helpers shared by the per-sprint checks. PROTECTED FILE."""

from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path
from typing import Any

from acceptance.core import BUCKETS, Context, EngineError
from acceptance.metrics import above_fold, median, p95
from acceptance.refs import (
    RefError,
    counted_elements,
    is_supported_page,
    load_fixture,
    load_golden,
    load_manifest,
    page_categories,
    parent_id,
)


def pages(ctx: Context, quick_n: int = 5, where=None) -> list[dict[str, Any]]:
    if "manifest" not in ctx.cache:
        ctx.cache["manifest"] = load_manifest(ctx.path("testpages"))
    items = [p for p in ctx.cache["manifest"]["pages"] if where is None or where(p)]
    if not items:
        raise RefError("no test pages of the required kind in testpages/manifest.json")
    return ctx.scaled(items, quick_n)


def supported(page: dict[str, Any]) -> bool:
    return is_supported_page(page)


def has_cat(*cats: str):
    return lambda p: bool(page_categories(p) & set(cats))


def not_js_dom(page: dict[str, Any]) -> bool:
    return "js-dom" not in page_categories(page)


def page_path(ctx: Context, page: dict[str, Any]) -> Path:
    return ctx.path("testpages") / page["file"]


def fixture(ctx: Context, page_id: str, bucket: str) -> dict[str, Any]:
    key = ("fixture", page_id, bucket)
    if key not in ctx.cache:
        ctx.cache[key] = load_fixture(ctx.path("fixtures"), page_id, bucket)
    return ctx.cache[key]


def fonts_args(ctx: Context) -> list[str]:
    return ["--fonts", str(ctx.path("fonts"))]


def font_files(ctx: Context) -> list[Path]:
    d = ctx.path("fonts")
    files = sorted(p for p in d.glob("*") if p.suffix.lower() in (".ttf", ".otf"))
    if not files:
        raise RefError("no font in fonts/ (Sprint 0 checklist: add an OFL font and its license)")
    return files


def engine_json(ctx: Context, command: str, page: dict[str, Any], bucket: str | None = None,
                extra: tuple[str, ...] = ()) -> tuple[Any, float]:
    """Run a page command once per runner invocation; returns (output, wall seconds)."""
    key = ("engine", command, page["id"], bucket, extra)
    if key not in ctx.cache:
        args = [command, str(page_path(ctx, page)), *fonts_args(ctx), "--json", *extra]
        if bucket:
            args += ["--bucket", bucket]
        t0 = time.perf_counter()
        out = ctx.engine().json(args)
        ctx.cache[key] = (out, time.perf_counter() - t0)
    return ctx.cache[key]


def engine_raw(ctx: Context, command: str, page: dict[str, Any], bucket: str,
               extra: tuple[str, ...] = ()) -> bytes:
    key = ("engine-raw", command, page["id"], bucket, extra)
    if key not in ctx.cache:
        args = [command, str(page_path(ctx, page)), *fonts_args(ctx), "--bucket", bucket, *extra]
        ctx.cache[key] = ctx.engine().run(args)
    return ctx.cache[key]


def golden(ctx: Context) -> dict[str, dict[str, Any]]:
    if "golden" not in ctx.cache:
        ctx.cache["golden"] = load_golden(ctx.path("golden_refs"))
    return ctx.cache["golden"]


def golden_page(ctx: Context, name: str) -> dict[str, Any]:
    for p in pages(ctx, 10**9):
        if p["id"] == f"golden/{name}":
            return p
    raise RefError(f"golden page golden/{name} is not in the manifest")


def run_harness(ctx: Context, name: str, args: list[str], timeout: float = 600):
    """Run a harness CLI; returns (exit code, parsed JSON or None, stderr text, seconds)."""
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(ctx.harness(name) + args, cwd=ctx.root, capture_output=True,
                              timeout=timeout)
    except subprocess.TimeoutExpired:
        return -1, None, f"timed out after {timeout}s", time.perf_counter() - t0
    secs = time.perf_counter() - t0
    err = proc.stderr.decode("utf-8", "replace")
    try:
        data = json.loads(proc.stdout.decode("utf-8")) if proc.stdout.strip() else None
    except (UnicodeDecodeError, json.JSONDecodeError):
        data = None
    if proc.returncode == 4:
        raise EngineError(f"harness/{name}.py is not implemented yet")
    return proc.returncode, data, err, secs


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=True), encoding="utf-8")


# --------------------------------------------------------------------------- oracle plans


def oracle_plan(fx: dict[str, Any], flips: tuple[str, ...] = (),
                height_delta: dict[str, float] | None = None) -> dict[str, Any]:
    """A plan built from the reference itself, with planted errors (for harness checks)."""
    vh = fx["viewport"]["height"]
    counted = {e["id"] for e in counted_elements(fx)}
    decision: dict[str, str] = {}
    for el in fx["elements"]:
        if el["id"] in counted:
            decision[el["id"]] = "inline" if above_fold(el["box"], vh) else "defer"
        else:
            decision[el["id"]] = "inline"
    for fid in flips:
        decision[fid] = "defer" if decision.get(fid) == "inline" else "inline"
    out = []
    n = 0
    for el in fx["elements"]:
        eid = el["id"]
        par = parent_id(eid)
        if par is not None and decision.get(par) == "defer":
            decision[eid] = "defer"
        entry = {"id": eid, "tag": el["tag"], "decision": decision[eid], "reason": None,
                 "src_start": None, "placeholder": None}
        if decision[eid] == "defer" and (par is None or decision.get(par) != "defer"):
            h = (el["box"] or {}).get("height", 0.0) + (height_delta or {}).get(eid, 0.0)
            entry["placeholder"] = {"fragment": f"f{n}", "height": max(0.0, h)}
            n += 1
        out.append(entry)
    return {"format": 1, "page": fx["page"], "bucket": fx["bucket"], "viewport": fx["viewport"],
            "cut": float(vh), "elements": out}


def planted_flips(fx: dict[str, Any], k: int = 4) -> tuple[str, ...]:
    """Deterministic elements to flip: alternately above and below the fold."""
    vh = fx["viewport"]["height"]
    els = [e for e in counted_elements(fx) if e["id"].count("/") >= 2]
    above = [e["id"] for e in els if above_fold(e["box"], vh)]
    below = [e["id"] for e in els if not above_fold(e["box"], vh)]
    picks = []
    for i in range(k):
        pool = above if i % 2 == 0 else below
        if pool:
            picks.append(pool[(len(pool) * (i + 1)) // (k + 1)])
    return tuple(dict.fromkeys(picks))


def planted_deltas(plan: dict[str, Any]) -> dict[str, float]:
    cycle = [3.0, -20.0, 1.5, 0.0, 40.0, -2.25, 7.0]
    roots = [e["id"] for e in plan["elements"] if e.get("placeholder")]
    return {r: cycle[i % len(cycle)] for i, r in enumerate(roots)}


# --------------------------------------------------------------------------- layout errors


def layout_error_stats(ctx: Context, page_list: list[dict[str, Any]], fields: tuple[str, ...]):
    """Per bucket: errors of predictable elements vs fixtures, and coverage."""
    stats = {b: {"errors": [], "predictable": 0, "counted": 0, "worst": []} for b in BUCKETS}
    for page in page_list:
        for b in BUCKETS:
            fx = fixture(ctx, page["id"], b)
            lay, _ = engine_json(ctx, "layout", page, b)
            eng = {e["id"]: e for e in lay.get("elements", [])}
            for el in counted_elements(fx):
                stats[b]["counted"] += 1
                e = eng.get(el["id"])
                if not e or not e.get("predictable") or not e.get("box"):
                    continue
                stats[b]["predictable"] += 1
                err = max(abs(float(e["box"][f]) - float(el["box"][f])) for f in fields)
                stats[b]["errors"].append(err)
                stats[b]["worst"].append((err, f"{page['id']} {b} {el['id']}"))
    return stats


def error_result(check_id: str, stats: dict, med_max: float, p95_max: float, what: str):
    from acceptance.core import verdict

    parts, ok_all, worst_p95, details = [], True, 0.0, []
    for b, s in stats.items():
        m, p = median(s["errors"]), p95(s["errors"])
        worst_p95 = max(worst_p95, p)
        good = bool(s["errors"]) and m <= med_max and p <= p95_max
        ok_all &= good
        parts.append(f"{b}: median {m:.2f} p95 {p:.2f} (n={len(s['errors'])})")
        for err, where in sorted(s["worst"], reverse=True)[:3]:
            details.append(f"worst {err:.2f}px {where}")
    return verdict(check_id, ok_all, f"{what} median <= {med_max:g} px, p95 <= {p95_max:g} px",
                   "; ".join(parts), "\n".join(details), worst_p95)


def coverage_result(check_id: str, stats: dict, minimum: float):
    from acceptance.core import pct, verdict

    worst, parts = 100.0, []
    for b, s in stats.items():
        c = pct(s["predictable"], s["counted"])
        worst = min(worst, c)
        parts.append(f"{b}: {c:.1f}% of {s['counted']}")
    return verdict(check_id, worst >= minimum, f">= {minimum:g}% predictable in every bucket",
                   "; ".join(parts), value=worst)


def page_resources(ctx: Context, page: dict[str, Any]) -> list[Path]:
    """Stylesheets a page uses, found by the runner itself (link, @import), transitively."""
    path = page_path(ctx, page)
    text = path.read_text(encoding="utf-8", errors="replace")
    found: list[Path] = []
    todo = []
    for m in re.finditer(r"<link\b[^>]*>", text, re.I):
        tag = m.group(0)
        if re.search(r"rel\s*=\s*[\"']?[^\"'>]*stylesheet", tag, re.I):
            h = re.search(r"href\s*=\s*[\"']([^\"']+)[\"']", tag, re.I)
            if h:
                todo.append((path.parent, h.group(1)))
    for m in re.finditer(r"<style\b[^>]*>(.*?)</style>", text, re.I | re.S):
        for im in re.finditer(r"@import\s+(?:url\()?\s*[\"']?([^\"')\s;]+)", m.group(1), re.I):
            todo.append((path.parent, im.group(1)))
    while todo:
        base, href = todo.pop()
        if re.match(r"^[a-z]+:", href, re.I) or href.startswith("//"):
            continue
        target = (base / href.split("?")[0].split("#")[0]).resolve()
        if target in found or not target.is_file():
            continue
        found.append(target)
        css = target.read_text(encoding="utf-8", errors="replace")
        for im in re.finditer(r"@import\s+(?:url\()?\s*[\"']?([^\"')\s;]+)", css, re.I):
            todo.append((target.parent, im.group(1)))
    return found
