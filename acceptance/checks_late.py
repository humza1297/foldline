"""Per-sprint checks, sprints 9-19. PROTECTED FILE."""

from __future__ import annotations

import ast
import base64
import json
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import venv
import zipfile
from contextlib import contextmanager
from pathlib import Path

from acceptance import gen
from acceptance.checks_early import golden_vs, recorded_results, run_mutated, testpages_copy
from acceptance.core import (
    BUCKETS,
    INFO,
    MOBILE,
    Context,
    EngineError,
    Result,
    check,
    fail,
    manual,
    pct,
    verdict,
)
from acceptance.helpers import (
    coverage_result,
    engine_json,
    engine_raw,
    error_result,
    fixture,
    fonts_args,
    has_cat,
    layout_error_stats,
    page_path,
    page_resources,
    pages,
    run_harness,
    supported,
    write_json,
)
from acceptance.metrics import (
    IMPLIED_TAGS,
    above_fold,
    calculated_cls,
    fold_stats,
    is_long_page,
    median,
    p95,
    placeholder_errors,
    placeholder_heights_in_style,
    reassemble,
    start_tag_at,
)
from acceptance.refs import counted_elements, is_descendant, layout_errors, plan_errors


def _ratio(cid, passed, total, target_pct, label="cases", detail=""):
    p = pct(passed, total)
    return verdict(cid, total > 0 and p >= target_pct, f">= {target_pct:g}% of {label}",
                   f"{p:.2f}% ({passed}/{total})", detail, p)


def _valid_layout(out, bucket=MOBILE):
    errs = layout_errors(out, bucket)
    return errs[0] if errs else None


# =========================================================================== sprint 9


def _golden_layout(ctx: Context, requires_ok):
    from acceptance.helpers import golden, golden_page

    selected = {n: o for n, o in golden(ctx).items() if requires_ok(set(o.get("requires", [])))}

    def boxes(name, b):
        out, _ = engine_json(ctx, "layout", golden_page(ctx, name), b)
        return {e["id"]: e["box"] for e in out.get("elements", []) if e.get("box")}

    saved = ctx.cache.get("golden")
    ctx.cache["golden"] = selected
    try:
        return golden_vs(ctx, boxes)
    finally:
        ctx.cache["golden"] = saved


@check("S9.1", 9, "Block layout exact on golden pages",
       "'layout' of golden pages that require only 'block' vs the hand-computed boxes",
       "max difference <= 0.01 px", better="lower")
def s9_1(ctx: Context) -> Result:
    worst, notes, n = _golden_layout(ctx, lambda r: r == {"block"})
    return verdict("S9.1", n > 0 and worst <= 0.01, "<= 0.01 px", f"max {worst:.3f} px over {n}",
                   "\n".join(notes[:15]), worst)


@check("S9.2", 9, "Block pages against Chromium",
       "height error of predictable elements on 'block' pages vs fixtures, every bucket",
       "median <= 1 px, p95 <= 4 px", better="lower")
def s9_2(ctx: Context) -> Result:
    return error_result("S9.2", layout_error_stats(ctx, pages(ctx, 3, has_cat("block")),
                                                   ("height",)), 1, 4, "height error")


@check("S9.3", 9, "Layout runs everywhere",
       "'layout' on every page and bucket; output validated (boxes, predictable, reasons)",
       "100% of page x bucket", better="higher")
def s9_3(ctx: Context) -> Result:
    good = total = 0
    bad = []
    for p in pages(ctx, 4):
        for b in BUCKETS:
            total += 1
            out, _ = engine_json(ctx, "layout", p, b)
            err = _valid_layout(out, b)
            if err:
                bad.append(f"{p['id']} {b}: {err}")
            else:
                good += 1
    return _ratio("S9.3", good, total, 100, "page x bucket", "\n".join(bad[:10]))


@check("S9.4", 9, "Layout time per page per bucket",
       "wall time of 'layout' (process start included), every page and bucket", "max <= 5 s",
       better="lower")
def s9_4(ctx: Context) -> Result:
    times = [engine_json(ctx, "layout", p, b)[1] for p in pages(ctx, 4) for b in BUCKETS]
    return verdict("S9.4", max(times) <= 5, "max <= 5 s",
                   f"median {statistics.median(times):.2f} s, p95 {p95(times):.2f} s, "
                   f"max {max(times):.2f} s", value=max(times))


@check("S9.5", 9, "Layout robustness",
       "30 mutated test pages (seed from the commit) through 'layout'", "30 of 30",
       zero_defect=True)
def s9_5(ctx: Context) -> Result:
    return run_mutated(ctx, "S9.5", "layout", 6 if ctx.quick else 30, _valid_layout)


@check("S9.6", 9, "Coverage on block pages",
       "share of rendered body elements on 'block' pages that are predictable",
       ">= 90% in every bucket", better="higher")
def s9_6(ctx: Context) -> Result:
    return coverage_result("S9.6", layout_error_stats(ctx, pages(ctx, 3, has_cat("block")),
                                                      ("height",)), 90)


# =========================================================================== sprint 10


@check("S10.1", 10, "Height error on supported pages",
       "predictable elements on every supported page vs fixtures, every bucket",
       "median <= 4 px, p95 <= 16 px", better="lower")
def s10_1(ctx: Context) -> Result:
    return error_result("S10.1", layout_error_stats(ctx, pages(ctx, 4, supported), ("height",)),
                        4, 16, "height error")


@check("S10.2", 10, "Coverage on supported pages",
       "share of rendered body elements on supported pages that are predictable",
       ">= 90% in every bucket", better="higher")
def s10_2(ctx: Context) -> Result:
    return coverage_result("S10.2", layout_error_stats(ctx, pages(ctx, 4, supported),
                                                       ("height",)), 90)


@check("S10.3", 10, "Vertical position error on supported pages",
       "|predicted y - reference y| of predictable elements, every bucket",
       "median <= 4 px, p95 <= 16 px", better="lower")
def s10_3(ctx: Context) -> Result:
    return error_result("S10.3", layout_error_stats(ctx, pages(ctx, 4, supported), ("y",)),
                        4, 16, "y error")


@check("S10.4", 10, "Golden pages with inline content exact",
       "golden pages requiring block and/or inline", "max difference <= 0.01 px", better="lower")
def s10_4(ctx: Context) -> Result:
    worst, notes, n = _golden_layout(ctx, lambda r: r <= {"block", "inline"})
    return verdict("S10.4", n > 0 and worst <= 0.01, "<= 0.01 px", f"max {worst:.3f} px over {n}",
                   "\n".join(notes[:15]), worst)


@check("S10.5", 10, "Random text robustness",
       "30 generated pages of random text in the bundled font (seed from the commit)",
       "30 of 30 valid", zero_defect=True)
def s10_5(ctx: Context) -> Result:
    rng = gen.rng_for(ctx.seed("S10.5", True))
    n = 6 if ctx.quick else 30
    good, bad = 0, []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(n):
            paras = "".join(
                f'<p style="width:{rng.randrange(40, 900)}px;font-size:{rng.randrange(8, 40)}px">'
                f"{gen.random_text(rng, rng.randrange(1, 400)).replace('<', ' ')}</p>"
                for _ in range(rng.randrange(1, 8)))
            path = Path(tmp) / f"t{i}.html"
            path.write_text(f"<!DOCTYPE html><html><head><meta charset=utf-8></head>"
                            f"<body>{paras}</body></html>", encoding="utf-8")
            try:
                out = ctx.engine().json(["layout", str(path), *fonts_args(ctx), "--bucket",
                                         MOBILE, "--json"])
                err = _valid_layout(out)
            except EngineError as exc:
                if "not implemented" in str(exc):
                    raise
                err = str(exc)
            if err:
                bad.append(f"page {i}: {err}")
            else:
                good += 1
    return verdict("S10.5", good == n, f"{n} of {n}", f"{good} of {n}", "\n".join(bad[:5]),
                   float(good))


# =========================================================================== sprint 11


@check("S11.1", 11, "Flex pages: height error",
       "predictable elements on 'flex' pages vs fixtures, every bucket",
       "median <= 4 px, p95 <= 16 px", better="lower")
def s11_1(ctx: Context) -> Result:
    return error_result("S11.1", layout_error_stats(ctx, pages(ctx, 3, has_cat("flex")),
                                                    ("height",)), 4, 16, "height error")


@check("S11.2", 11, "Flex pages: x and width error",
       "max(|x error|, |width error|) of predictable elements on 'flex' pages",
       "median <= 4 px, p95 <= 16 px", better="lower")
def s11_2(ctx: Context) -> Result:
    return error_result("S11.2", layout_error_stats(ctx, pages(ctx, 3, has_cat("flex")),
                                                    ("x", "width")), 4, 16, "x/width error")


@check("S11.3", 11, "Coverage on flex pages", "predictable share on 'flex' pages",
       ">= 90% in every bucket", better="higher")
def s11_3(ctx: Context) -> Result:
    return coverage_result("S11.3", layout_error_stats(ctx, pages(ctx, 3, has_cat("flex")),
                                                       ("height",)), 90)


@check("S11.4", 11, "All golden pages exact", "every golden page, every bucket",
       "max difference <= 0.01 px", better="lower")
def s11_4(ctx: Context) -> Result:
    worst, notes, n = _golden_layout(ctx, lambda r: True)
    return verdict("S11.4", n > 0 and worst <= 0.01, "<= 0.01 px", f"max {worst:.3f} px over {n}",
                   "\n".join(notes[:15]), worst)


# =========================================================================== sprint 12


def would_be_false_deferrals(ctx: Context, quick_n: int = 4) -> list[str]:
    out = []
    for p in pages(ctx, quick_n):
        for b in BUCKETS:
            fx = fixture(ctx, p["id"], b)
            vh = fx["viewport"]["height"]
            lay, _ = engine_json(ctx, "layout", p, b)
            eng = {e["id"]: e for e in lay.get("elements", [])}
            if eng.get("html", {}).get("predictable") is False:
                continue  # the whole page is refused: nothing will be deferred
            for el in counted_elements(fx):
                if not above_fold(el["box"], vh):
                    continue
                e = eng.get(el["id"])
                if e is None:
                    out.append(f"{p['id']} {b} {el['id']}: missing from the layout")
                elif e.get("predictable") and e.get("box") and e["box"]["y"] >= vh:
                    out.append(f"{p['id']} {b} {el['id']}: predicted below the fold")
    return out


@check("S12.1", 12, "No confident wrong fold prediction",
       "elements above the fold in the reference but predictable and predicted below it (or "
       "missing), every page and bucket", "0", zero_defect=True)
def s12_1(ctx: Context) -> Result:
    bad = would_be_false_deferrals(ctx)
    return verdict("S12.1", not bad, "0", str(len(bad)), "\n".join(bad[:15]), float(len(bad)))


@check("S12.2", 12, "Unsupported features flagged",
       "elements whose reference style is grid/inline-grid or float, and the manifest's "
       "js_sized ids, are predictable=false", "100% of such elements", better="higher")
def s12_2(ctx: Context) -> Result:
    good = total = 0
    bad = []
    for p in pages(ctx, 10**9):
        js = set(p.get("js_sized", []))
        for b in BUCKETS:
            fx = fixture(ctx, p["id"], b)
            targets = [el["id"] for el in counted_elements(fx)
                       if el["style"]["display"] in ("grid", "inline-grid")
                       or el["style"]["float"] in ("left", "right") or el["id"] in js]
            if not targets:
                continue
            lay, _ = engine_json(ctx, "layout", p, b)
            eng = {e["id"]: e for e in lay.get("elements", [])}
            refused = eng.get("html", {}).get("predictable") is False
            for t in targets:
                total += 1
                if refused or eng.get(t, {}).get("predictable") is False:
                    good += 1
                elif len(bad) < 10:
                    bad.append(f"{p['id']} {b} {t}")
    return _ratio("S12.2", good, total, 100, "elements", "\n".join(bad))


INJECTIONS = ["display:grid", "float:left", "float:right", "position:absolute",
              "transform:translateY(10px)", "columns:2", "writing-mode:vertical-rl",
              "display:table", "position:fixed"]
BLOCK_TAGS = ("div", "section", "article", "main", "aside", "header", "footer", "ul", "p")


@check("S12.3", 12, "Injected unsupported CSS is flagged",
       "200 pages with an unsupported style injected into one block element (seed from the "
       "commit); that element (matched by src_start) and its descendants must be predictable=false",
       "200 of 200", zero_defect=True)
def s12_3(ctx: Context) -> Result:
    rng = gen.rng_for(ctx.seed("S12.3", True))
    n = 20 if ctx.quick else 200
    src_pages = pages(ctx, 10**9, supported)
    good, bad = 0, []
    root = testpages_copy(ctx)
    for i in range(n):
        p = rng.choice(src_pages)
        data = page_path(ctx, p).read_bytes()
        starts = [m.start() for m in re.finditer(rb"<(?:%s)(?=[\s>])" %
                                                  b"|".join(t.encode() for t in BLOCK_TAGS), data)]
        starts = [s for s in starts if b"style=" not in data[s:data.find(b">", s)]]
        body = data.find(b"<body")
        starts = [s for s in starts if s > body]
        if not starts:
            continue
        s = rng.choice(starts)
        gt = data.find(b">", s)
        css = rng.choice(INJECTIONS)
        attr = f' style="{css}"'.encode()
        mutated = data[:gt] + attr + data[gt:]
        target = (root / p["file"]).parent / f"acceptance-inject-{i}.html"
        target.write_bytes(mutated)
        try:
            out = ctx.engine().json(["layout", str(target), *fonts_args(ctx), "--bucket", MOBILE,
                                     "--json"])
        except EngineError as exc:
            if "not implemented" in str(exc):
                raise
            bad.append(f"{p['id']} +{css}: {exc}")
            continue
        finally:
            target.unlink(missing_ok=True)
        els = out.get("elements", []) if isinstance(out, dict) else []
        hit = next((e for e in els if e.get("src_start") == s), None)
        if out.get("elements") and els[0].get("predictable") is False:
            good += 1
        elif hit is None:
            bad.append(f"{p['id']} +{css}: no element reports src_start {s}")
        elif hit.get("predictable") is False and all(
                e.get("predictable") is False for e in els if is_descendant(e["id"], hit["id"])):
            good += 1
        else:
            bad.append(f"{p['id']} +{css} at {hit['id']}: predicted anyway")
    total = good + len(bad)
    return verdict("S12.3", total > 0 and good == total, "all flagged", f"{good} of {total}",
                   "\n".join(bad[:10]), float(good))


@check("S12.4", 12, "Pages whose DOM is built by scripts are refused",
       "on 'js-dom' pages the html element is predictable=false", "100% of page x bucket",
       better="higher")
def s12_4(ctx: Context) -> Result:
    good = total = 0
    for p in pages(ctx, 10**9, has_cat("js-dom")):
        for b in BUCKETS:
            total += 1
            out, _ = engine_json(ctx, "layout", p, b)
            els = {e["id"]: e for e in out.get("elements", [])}
            good += els.get("html", {}).get("predictable") is False
    return _ratio("S12.4", good, total, 100, "page x bucket")


# =========================================================================== sprint 13


def plans(ctx: Context, quick_n: int = 4):
    for p in pages(ctx, quick_n):
        for b in BUCKETS:
            out, secs = engine_json(ctx, "plan", p, b)
            yield p, b, fixture(ctx, p["id"], b), out, secs


def fold_totals(ctx: Context):
    key = ("fold_totals", ctx.quick)
    if key not in ctx.cache:
        per = {b: {"agree": 0, "total": 0, "fd": [], "errs": [], "cls": []} for b in BUCKETS}
        for p, b, fx, plan, _ in plans(ctx, 10**9):
            s = fold_stats(fx, plan)
            per[b]["agree"] += s["agree"]
            per[b]["total"] += s["total"]
            per[b]["fd"] += [f"{p['id']} {e}" for e in s["false_deferrals"]]
            per[b]["errs"] += [e for _, e in placeholder_errors(fx, plan)]
            per[b]["cls"].append((calculated_cls(fx, plan), p["id"]))
        ctx.cache[key] = per
    return ctx.cache[key]


def crit_fold(ctx: Context, cid: str) -> Result:
    per = fold_totals(ctx)
    vals = {b: pct(v["agree"], v["total"]) for b, v in per.items()}
    low = min(vals.values())
    return verdict(cid, low >= 95.0, ">= 95% in every bucket",
                   "; ".join(f"{b}: {v:.2f}%" for b, v in vals.items()), value=low)


def crit_false(ctx: Context, cid: str) -> Result:
    fd = [x for v in fold_totals(ctx).values() for x in v["fd"]]
    return verdict(cid, not fd, "0", str(len(fd)), "\n".join(fd[:15]), float(len(fd)))


def crit_height(ctx: Context, cid: str) -> Result:
    errs = [e for v in fold_totals(ctx).values() for e in v["errs"]]
    m, p = median(errs), p95(errs)
    return verdict(cid, m <= 4 and p <= 16, "median <= 4 px, p95 <= 16 px",
                   f"median {m:.2f} px, p95 {p:.2f} px over {len(errs)} placeholders",
                   "" if errs else "no placeholders at all", p)


def crit_cls(ctx: Context, cid: str) -> Result:
    per = fold_totals(ctx)
    worst = {b: max(v["cls"]) for b, v in per.items()}
    top = max(x[0] for x in worst.values())
    return verdict(cid, top <= 0.01, "<= 0.01 for every page in every bucket",
                   "; ".join(f"{b}: max {c:.4f} ({pid})" for b, (c, pid) in worst.items()),
                   value=top)


@check("S13.1", 13, "Fold agreement (success criterion 1)",
       "share of rendered body elements whose inline/defer decision matches the reference, "
       "pooled over all pages, per bucket", ">= 95% in every bucket", better="higher",
       full_in_regression=True)
def s13_1(ctx: Context) -> Result:
    return crit_fold(ctx, "S13.1")


@check("S13.2", 13, "False deferrals (success criterion 2)",
       "elements deferred (or missing) but above the fold in the reference, all pages and buckets",
       "0", zero_defect=True, full_in_regression=True)
def s13_2(ctx: Context) -> Result:
    return crit_false(ctx, "S13.2")


@check("S13.3", 13, "Placeholder height error (success criterion 3)",
       "|placeholder height - reference height| over all placeholder roots, all pages and buckets",
       "median <= 4 px, p95 <= 16 px", better="lower", full_in_regression=True)
def s13_3(ctx: Context) -> Result:
    return crit_height(ctx, "S13.3")


@check("S13.4", 13, "Calculated CLS (success criterion 4)",
       "runner's calculated CLS per page and bucket (docs/interfaces.md)",
       "<= 0.01 for every page in every bucket", better="lower", full_in_regression=True)
def s13_4(ctx: Context) -> Result:
    return crit_cls(ctx, "S13.4")


@check("S13.5", 13, "Never defer the unpredictable",
       "placeholder roots and their descendants are predictable=true in 'layout'", "0 violations",
       zero_defect=True)
def s13_5(ctx: Context) -> Result:
    bad = []
    for p, b, _fx, plan, _ in plans(ctx):
        lay, _ = engine_json(ctx, "layout", p, b)
        pred = {e["id"]: e.get("predictable") for e in lay.get("elements", [])}
        for e in plan.get("elements", []):
            if e.get("decision") == "defer" and pred.get(e["id"]) is not True:
                bad.append(f"{p['id']} {b} {e['id']}")
    return verdict("S13.5", not bad, "0 violations", str(len(bad)), "\n".join(bad[:10]),
                   float(len(bad)))


@check("S13.6", 13, "Plans are well-formed",
       "every plan validated: decisions, placeholder roots, deferred subtrees",
       "100% of page x bucket", better="higher")
def s13_6(ctx: Context) -> Result:
    good = total = 0
    bad = []
    for p, b, _, plan, _ in plans(ctx):
        total += 1
        errs = plan_errors(plan, b)
        if errs:
            bad.append(f"{p['id']} {b}: {errs[0]}")
        else:
            good += 1
    return _ratio("S13.6", good, total, 100, "page x bucket", "\n".join(bad[:10]))


@check("S13.7", 13, "Harness agrees on the engine's plans",
       "harness/compare.py fold and harness/shift.py on the engine's plans vs the runner",
       "equal (1e-6)")
def s13_7(ctx: Context) -> Result:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        exp = {}
        for p, b, fx, plan, _ in plans(ctx, 3):
            write_json(Path(tmp) / p["id"] / f"{b}.json", plan)
            exp[(p["id"], b)] = (fx, plan)
        code, fold, err, _ = run_harness(ctx, "compare", ["fold", "--fixtures",
                                                         str(ctx.path("fixtures")), "--plans",
                                                         tmp, "--json"])
        code2, shift, err2, _ = run_harness(ctx, "shift", ["--fixtures", str(ctx.path("fixtures")),
                                                          "--plans", tmp, "--json"])
    if code or code2 or not isinstance(fold, dict) or not isinstance(shift, dict):
        return fail("S13.7", "equal", "harness failed", (err + err2)[-300:])
    for b in BUCKETS:
        a = t = 0
        for (_pid, bb), (fx, plan) in exp.items():
            if bb == b:
                s = fold_stats(fx, plan)
                a, t = a + s["agree"], t + s["total"]
        got = fold.get("per_bucket", {}).get(b, {}).get("fold_agreement")
        if not isinstance(got, (int, float)) or abs(got - (a / t if t else 0)) > 1e-6:
            bad.append(f"fold {b}: {got} vs {a / t if t else 0}")
    for (pid, b), (fx, plan) in exp.items():
        got = shift.get("pages", {}).get(pid, {}).get(b)
        if not isinstance(got, (int, float)) or abs(got - calculated_cls(fx, plan)) > 1e-6:
            bad.append(f"cls {pid} {b}: {got}")
    return verdict("S13.7", not bad, "equal", "equal" if not bad else f"{len(bad)} differences",
                   "\n".join(bad[:10]))


@check("S13.8", 13, "Plan time per page per bucket", "wall time of 'plan', every page and bucket",
       "max <= 5 s", better="lower")
def s13_8(ctx: Context) -> Result:
    times = [secs for *_, secs in plans(ctx)]
    return verdict("S13.8", max(times) <= 5, "max <= 5 s",
                   f"median {statistics.median(times):.2f} s, max {max(times):.2f} s",
                   value=max(times))


@check("S13.9", 13, "Planner robustness",
       "30 mutated pages (seed from the commit) through 'plan'; output well-formed",
       "30 of 30", zero_defect=True)
def s13_9(ctx: Context) -> Result:
    return run_mutated(ctx, "S13.9", "plan", 6 if ctx.quick else 30,
                       lambda o: (plan_errors(o, MOBILE) or [None])[0])


manual("M13.1", 13, "Fold line looks right",
       "scripts/try_plan.sh PAGE 360x800 for 3 pages; open in Chrome", "deferred parts are "
       "below the line")


# =========================================================================== sprint 14


def responses(ctx: Context, page, bucket):
    first = engine_raw(ctx, "first-response", page, bucket)
    frags, _ = engine_json(ctx, "fragments", page, bucket)
    fr = {k: str(v).encode("utf-8") for k, v in (frags.get("fragments") or {}).items()}
    return first, fr


@check("S14.1", 14, "Payload ratio (success criterion 5)",
       "first-response bytes / page bytes at 360x800, every long page (>= 2 viewports tall)",
       "<= 0.40 for every long page", better="lower", full_in_regression=True)
def s14_1(ctx: Context) -> Result:
    worst, rows, n = 0.0, [], 0
    for p in pages(ctx, 10**9):
        if not is_long_page(fixture(ctx, p["id"], MOBILE)):
            continue
        n += 1
        first, _ = responses(ctx, p, MOBILE)
        r = len(first) / max(1, len(page_path(ctx, p).read_bytes()))
        worst = max(worst, r)
        if r > 0.40:
            rows.append(f"{p['id']}: {r:.3f}")
    return verdict("S14.1", n > 0 and worst <= 0.40, "<= 0.40", f"max {worst:.3f} over {n} pages",
                   "\n".join(rows[:15]), worst)


@check("S14.2", 14, "Above-the-fold content is in the first response",
       "every element above the fold in the reference: inline in the plan, its src_start points "
       "at its start tag, and that offset is outside every removed range", "0 violations",
       zero_defect=True, full_in_regression=True)
def s14_2(ctx: Context) -> Result:
    bad = []
    for p, b, fx, plan, _ in plans(ctx, 10**9 if not ctx.quick else 4):
        src = page_path(ctx, p).read_bytes()
        first, frags = responses(ctx, p, b)
        _, ranges, _ = reassemble(first, frags)
        eng = {e["id"]: e for e in plan.get("elements", [])}
        vh = fx["viewport"]["height"]
        for el in counted_elements(fx):
            if not above_fold(el["box"], vh):
                continue
            e = eng.get(el["id"])
            ss = e.get("src_start") if e else None
            if e is None or e.get("decision") == "defer":
                bad.append(f"{p['id']} {b} {el['id']}: not inline")
            elif ss is None:
                if el["tag"] not in IMPLIED_TAGS:
                    bad.append(f"{p['id']} {b} {el['id']}: no src_start")
            elif not start_tag_at(src, ss, el["tag"]):
                bad.append(f"{p['id']} {b} {el['id']}: src_start {ss} is not its start tag")
            elif any(a <= ss < z for a, z in ranges):
                bad.append(f"{p['id']} {b} {el['id']}: removed from the first response")
    return verdict("S14.2", not bad, "0 violations", str(len(bad)), "\n".join(bad[:15]),
                   float(len(bad)))


@check("S14.3", 14, "First response + fragments = original page",
       "the runner's own reassembly (docs/interfaces.md) must give back the page byte for byte",
       "100% of page x bucket", better="higher", full_in_regression=True)
def s14_3(ctx: Context) -> Result:
    good = total = 0
    bad = []
    for p in pages(ctx, 4):
        src = page_path(ctx, p).read_bytes()
        for b in BUCKETS:
            total += 1
            first, frags = responses(ctx, p, b)
            rebuilt, _, errs = reassemble(first, frags)
            if rebuilt == src and not errs:
                good += 1
            else:
                bad.append(f"{p['id']} {b}: {errs[0] if errs else 'bytes differ'}")
    return _ratio("S14.3", good, total, 100, "page x bucket", "\n".join(bad[:10]))


@check("S14.4", 14, "Streamed chunks", "'stream': chunk 1 + last chunk = first response; middle "
       "chunks are <template data-foldline-fragment> wrappers of each fragment, in order",
       "100% of page x bucket", better="higher")
def s14_4(ctx: Context) -> Result:
    good = total = 0
    bad = []
    for p in pages(ctx, 4):
        for b in BUCKETS:
            total += 1
            first, frags = responses(ctx, p, b)
            out, _ = engine_json(ctx, "stream", p, b)
            chunks = [str(c).encode("utf-8") for c in out.get("chunks", [])]
            order = [m.group(1).decode() for m in re.finditer(rb' data-foldline="([^"]+)"', first)]
            want_mid = [f'<template data-foldline-fragment="{f}">'.encode() + frags.get(f, b"") +
                        b"</template>" for f in order]
            okay = len(chunks) >= 2 and chunks[0] + chunks[-1] == first and \
                chunks[1:-1] == want_mid
            if okay:
                good += 1
            else:
                bad.append(f"{p['id']} {b}")
    return _ratio("S14.4", good, total, 100, "page x bucket", "\n".join(bad[:10]))


@check("S14.5", 14, "Placeholder heights in the first response",
       "the style block reserves exactly each plan placeholder height", "100% of placeholders",
       better="higher")
def s14_5(ctx: Context) -> Result:
    good = total = 0
    bad = []
    for p, b, _fx, plan, _ in plans(ctx):
        first, _ = responses(ctx, p, b)
        style = placeholder_heights_in_style(first)
        for e in plan.get("elements", []):
            ph = e.get("placeholder")
            if not ph:
                continue
            total += 1
            got = style.get(ph["fragment"])
            if got is not None and abs(got - float(ph["height"])) <= 0.005:
                good += 1
            elif len(bad) < 10:
                bad.append(f"{p['id']} {b} {e['id']}: {got} vs {ph['height']}")
    if total == 0:
        return fail("S14.5", "100%", "no placeholders at all")
    return _ratio("S14.5", good, total, 100, "placeholders", "\n".join(bad))


@check("S14.6", 14, "Loader script", "src/foldline/static/foldline.js uses IntersectionObserver "
       "and reads data-foldline / data-base", "all present")
def s14_6(ctx: Context) -> Result:
    js = (ctx.path("src") / "foldline" / "static" / "foldline.js").read_text(encoding="utf-8")
    need = ["IntersectionObserver", "data-foldline", "base"]
    missing = [n for n in need if n not in js]
    return verdict("S14.6", not missing, "all present", f"{len(js.encode())} bytes",
                   f"missing: {missing}" if missing else "")


@check("S14.7", 14, "Harness payload agrees on engine output",
       "harness/payload.py on the engine's first responses vs the runner", "equal")
def s14_7(ctx: Context) -> Result:
    bad, exp = [], {}
    with tempfile.TemporaryDirectory() as tmp:
        for p in pages(ctx, 4):
            first, _ = responses(ctx, p, MOBILE)
            path = Path(tmp) / p["id"] / f"{MOBILE}.html"
            path.parent.mkdir(parents=True)
            path.write_bytes(first)
            exp[p["id"]] = (len(first), len(page_path(ctx, p).read_bytes()))
        code, data, err, _ = run_harness(ctx, "payload", [
            "--pages", str(ctx.path("testpages")), "--first-responses", tmp,
            "--fixtures", str(ctx.path("fixtures")), "--json"])
    if code != 0 or not isinstance(data, dict):
        return fail("S14.7", "equal", f"exit {code}", err[-300:])
    for pid, (fb, full) in exp.items():
        g = data.get("pages", {}).get(pid, {})
        if (g.get("first_bytes"), g.get("full_bytes")) != (fb, full):
            bad.append(f"{pid}: {g}")
    return verdict("S14.7", not bad, "equal", f"{len(exp) - len(bad)} of {len(exp)}",
                   "\n".join(bad))


manual("M14.1", 14, "No visible jump",
       "scripts/try_stream.sh PAGE 360x800; open the printed address in Chrome (DevTools device "
       "toolbar 360x800); scroll slowly to the end", "content appears without anything jumping")


# =========================================================================== sprint 15


@contextmanager
def fonts_at(ctx: Context, fonts: Path):
    """Temporarily point the context's fonts directory somewhere else."""
    saved = ctx.paths.get("fonts")
    ctx.paths["fonts"] = fonts
    try:
        yield
    finally:
        if saved is None:
            ctx.paths.pop("fonts", None)
        else:
            ctx.paths["fonts"] = saved


def _cache_cmd(ctx: Context, cmd: str, cache: Path, *args: str):
    return ctx.engine().json([cmd, *args, *fonts_args(ctx), "--cache", str(cache), "--json"])


def _strip(obj) -> dict:
    return {k: v for k, v in (obj or {}).items() if k not in ("cache", "timing_ms")}


def _cache_env(ctx: Context, tmp: Path, quick_n: int = 4):
    """Copy pages and fonts to tmp, fill the cache, return (page list, entries by key)."""
    tp, fonts = tmp / "testpages", tmp / "fonts"
    shutil.copytree(ctx.path("testpages"), tp)
    shutil.copytree(ctx.path("fonts"), fonts)
    cache = tmp / "cache"
    plist = pages(ctx, quick_n)
    entries = {}
    with fonts_at(ctx, fonts):
        for p in plist:
            for b in BUCKETS:
                out = _cache_cmd(ctx, "cache-plan", cache, str(tp / p["file"]), "--bucket", b)
                entries[out["cache"]["key"]] = (p, b, out)
    return tp, fonts, cache, plist, entries


def _stale(ctx: Context, cache: Path, fonts: Path) -> set[str]:
    with fonts_at(ctx, fonts):
        return set(_cache_cmd(ctx, "cache-check", cache)["stale"])


@check("S15.1", 15, "Dependencies are complete",
       "cache-plan deps vs the runner's own scan: the page, every linked/imported stylesheet, "
       "and a font for every page with text", "100% of entries", better="higher")
def s15_1(ctx: Context) -> Result:
    good, bad = 0, []
    with tempfile.TemporaryDirectory() as tmp:
        tp, fonts, cache, plist, entries = _cache_env(ctx, Path(tmp))
        for _key, (p, b, out) in entries.items():
            deps = {Path(d["path"]).resolve() for d in out["cache"]["deps"]}
            kinds = {d["kind"] for d in out["cache"]["deps"]}
            page = (tp / p["file"]).resolve()
            sheets = set()
            for s in page_resources(ctx, p):
                rel = s.relative_to(ctx.path("testpages").resolve())
                sheets.add((tp / rel).resolve())
            missing = ({page} | sheets) - deps
            if missing or "font" not in kinds:
                bad.append(f"{p['id']} {b}: missing {sorted(str(m.name) for m in missing)}"
                           f"{'' if 'font' in kinds else ' and no font'}")
            else:
                good += 1
    return _ratio("S15.1", good, len(entries), 100, "entries", "\n".join(bad[:10]))


@check("S15.2", 15, "Exact invalidation",
       "in a temporary copy: change a stylesheet, a page and a font in turn; cache-check must "
       "report exactly the entries that depend on the changed file", "3 of 3 exact",
       zero_defect=True)
def s15_2(ctx: Context) -> Result:
    notes, hits = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        tp, fonts, cache, plist, entries = _cache_env(ctx, Path(tmp))
        deps = {k: {Path(d["path"]).resolve() for d in out["cache"]["deps"]}
                for k, (_, _, out) in entries.items()}
        all_sheets = sorted({d for ds in deps.values() for d in ds if d.suffix == ".css"})
        changes = []
        if all_sheets:
            changes.append(("stylesheet", all_sheets[0], b"\n/* acceptance edit */\n"))
        changes.append(("page", (tp / plist[0]["file"]).resolve(), b"\n<!-- acceptance edit -->\n"))
        font = sorted(fonts.glob("*.*tf"))[0].resolve()
        changes.append(("font", font, b"\0\0\0\0"))
        for kind, path, extra in changes:
            with open(path, "ab") as fh:
                fh.write(extra)
            want = {k for k, ds in deps.items() if path in ds}
            got = _stale(ctx, cache, fonts)
            if got == want and want:
                hits += 1
            else:
                notes.append(f"{kind} {path.name}: stale {len(got)} vs expected {len(want)}")
            for k in want:  # refresh, so the next change starts clean
                p, b, _ = entries[k]
                with fonts_at(ctx, fonts):
                    _cache_cmd(ctx, "cache-plan", cache, str(tp / p["file"]), "--bucket", b)
    n = len(changes)
    return verdict("S15.2", hits == n, f"{n} of {n} exact", f"{hits} of {n}", "\n".join(notes),
                   float(hits))


@check("S15.3", 15, "Hits and misses", "first cache-plan is a miss, the second a hit, with the "
       "same plan", "100% of entries", better="higher")
def s15_3(ctx: Context) -> Result:
    good = 0
    with tempfile.TemporaryDirectory() as tmp:
        tp, fonts, cache, plist, entries = _cache_env(ctx, Path(tmp), 3)
        with fonts_at(ctx, fonts):
            for _key, (p, b, first) in entries.items():
                again = _cache_cmd(ctx, "cache-plan", cache, str(tp / p["file"]), "--bucket", b)
                good += (first["cache"]["status"] == "miss" and again["cache"]["status"] == "hit"
                         and _strip(first) == _strip(again))
    return _ratio("S15.3", good, len(entries), 100, "entries")


@check("S15.4", 15, "Cached plans equal fresh plans",
       "cache-plan output (cache field removed) vs a cold 'plan' run", "100% of entries",
       better="higher")
def s15_4(ctx: Context) -> Result:
    good, bad = 0, []
    with tempfile.TemporaryDirectory() as tmp:
        tp, fonts, cache, plist, entries = _cache_env(ctx, Path(tmp), 3)
        for _key, (p, b, out) in entries.items():
            cold = ctx.engine().json(["plan", str(tp / p["file"]), "--fonts", str(fonts),
                                      "--bucket", b, "--json"])
            a = {k: v for k, v in out.items() if k not in ("cache", "timing_ms")}
            c = {k: v for k, v in cold.items() if k != "timing_ms"}
            if a == c:
                good += 1
            else:
                bad.append(f"{p['id']} {b}")
    return _ratio("S15.4", good, len(entries), 100, "entries", "\n".join(bad[:10]))


@check("S15.5", 15, "Cache hits are fast",
       "median wall time of a hit vs a miss (process start included)", "hit <= 50% of miss",
       better="lower")
def s15_5(ctx: Context) -> Result:
    miss, hit = [], []
    with tempfile.TemporaryDirectory() as tmp:
        tp, fonts, cache, plist, _ = _cache_env(ctx, Path(tmp), 3)
        cache2 = Path(tmp) / "cache2"
        for p in plist:
            for target, bucket_times in ((cache2, miss), (cache2, hit)):
                t0 = time.perf_counter()
                ctx.engine().json(["cache-plan", str(tp / p["file"]), "--fonts", str(fonts),
                                   "--cache", str(target), "--bucket", MOBILE, "--json"])
                bucket_times.append(time.perf_counter() - t0)
    r = median(hit) / median(miss) if median(miss) else 1.0
    return verdict("S15.5", r <= 0.5, "<= 50%", f"{100 * r:.0f}% (hit {median(hit):.2f} s, "
                   f"miss {median(miss):.2f} s)", value=r)


@check("S15.6", 15, "Never serve a stale plan",
       "50 random edits to stylesheets and pages in a copy (seed from the commit); after each, "
       "every cache-plan equals a cold plan", "50 of 50", zero_defect=True)
def s15_6(ctx: Context) -> Result:
    rng = gen.rng_for(ctx.seed("S15.6", True))
    n = 10 if ctx.quick else 50
    good, bad = 0, []
    with tempfile.TemporaryDirectory() as tmp:
        tp, fonts, cache, plist, entries = _cache_env(ctx, Path(tmp), 3)
        files = sorted({Path(d["path"]) for _, _, o in entries.values() for d in o["cache"]["deps"]
                        if d["kind"] in ("page", "stylesheet")})
        for i in range(n):
            f = rng.choice(files)
            text = f.read_text(encoding="utf-8", errors="replace")
            edit = rng.choice(["\n.acc%d{margin-top:%dpx}\n" % (i, rng.randrange(1, 300)),
                               "\n<!-- %d -->\n" % i]) if f.suffix != ".css" else \
                "\nbody{padding-top:%dpx}\n" % rng.randrange(0, 50)
            f.write_text(text + edit, encoding="utf-8")
            p, b, _ = rng.choice(list(entries.values()))
            args = [str(tp / p["file"]), "--fonts", str(fonts), "--bucket", b, "--json"]
            cached = ctx.engine().json(["cache-plan", *args[:3], "--cache", str(cache),
                                        *args[3:]])
            cold = ctx.engine().json(["plan", *args])
            a = {k: v for k, v in cached.items() if k not in ("cache", "timing_ms")}
            c = {k: v for k, v in cold.items() if k != "timing_ms"}
            if a == c:
                good += 1
            else:
                bad.append(f"edit {i} ({f.name}) then {p['id']} {b}: stale plan served")
    return verdict("S15.6", good == n, f"{n} of {n}", f"{good} of {n}", "\n".join(bad[:10]),
                   float(good))


# =========================================================================== sprints 16-17

PROBE_DJANGO = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
jobs = json.loads(sys.argv[2])
import django
from django.conf import settings
settings.configure(DEBUG=False, SECRET_KEY="acceptance", ALLOWED_HOSTS=["testserver"],
    ROOT_URLCONF="__main__", INSTALLED_APPS=["foldline.adapters.django"],
    MIDDLEWARE=["foldline.adapters.django.middleware.FoldlineMiddleware"],
    FOLDLINE={"FONTS_DIR": sys.argv[3], "CACHE_DIR": sys.argv[4]})
from django.http import HttpResponse, JsonResponse, StreamingHttpResponse
from django.urls import path
def page(request, n):
    return HttpResponse(open(jobs[n][0], "rb").read(), content_type="text/html; charset=utf-8")
def optout(request, n):
    r = page(request, n); r["X-Foldline"] = "off"; return r
urlpatterns = [path("p/<int:n>", page), path("off/<int:n>", optout),
    path("json", lambda r: JsonResponse({"a": 1})),
    path("stream", lambda r: StreamingHttpResponse(iter([b"<html><body>", b"x</body></html>"]),
                                                   content_type="text/html"))]
django.setup()
from django.test import Client
c = Client()
def get(url, bucket):
    r = c.get(url, HTTP_X_FOLDLINE_BUCKET=bucket)
    body = b"".join(r.streaming_content) if r.streaming else r.content
    return r.status_code, body
""" + r"""
import base64, re
out = {"pages": [], "passthrough": {}}
for n, (p, bucket) in enumerate(jobs):
    status, body = get(f"/p/{n}", bucket)
    m = re.search(rb'<script data-foldline-loader data-base="([^"]*)" src="([^"]*)"', body)
    frags = {}
    if m:
        for fid in re.findall(rb' data-foldline="([^"]+)"', body):
            s, b = get(m.group(1).decode() + fid.decode(), bucket)
            frags[fid.decode()] = [s, base64.b64encode(b).decode()]
    out["pages"].append({"status": status, "body": base64.b64encode(body).decode(),
                         "base": m.group(1).decode() if m else None,
                         "src": m.group(2).decode() if m else None, "fragments": frags})
for name in ("json", "stream", "off/0"):
    s, b = get("/" + name, "360x800")
    out["passthrough"][name] = base64.b64encode(b).decode()
print(json.dumps(out))
"""

PROBE_FLASK = r"""
import json, sys, base64, re
sys.path.insert(0, sys.argv[1])
jobs = json.loads(sys.argv[2])
from flask import Flask, Response, jsonify
from foldline.adapters.flask.extension import Foldline
app = Flask("acceptance")
app.config.update(FOLDLINE_FONTS_DIR=sys.argv[3], FOLDLINE_CACHE_DIR=sys.argv[4])
@app.route("/p/<int:n>")
def page(n):
    return Response(open(jobs[n][0], "rb").read(), content_type="text/html; charset=utf-8")
@app.route("/off/<int:n>")
def optout(n):
    r = page(n); r.headers["X-Foldline"] = "off"; return r
@app.route("/json")
def js():
    return jsonify(a=1)
@app.route("/stream")
def stream():
    return Response(iter([b"<html><body>", b"x</body></html>"]), content_type="text/html")
Foldline(app)
c = app.test_client()
def get(url, bucket):
    r = c.get(url, headers={"X-Foldline-Bucket": bucket})
    return r.status_code, r.get_data()
out = {"pages": [], "passthrough": {}}
for n, (p, bucket) in enumerate(jobs):
    status, body = get(f"/p/{n}", bucket)
    m = re.search(rb'<script data-foldline-loader data-base="([^"]*)" src="([^"]*)"', body)
    frags = {}
    if m:
        for fid in re.findall(rb' data-foldline="([^"]+)"', body):
            s, b = get(m.group(1).decode() + fid.decode(), bucket)
            frags[fid.decode()] = [s, base64.b64encode(b).decode()]
    out["pages"].append({"status": status, "body": base64.b64encode(body).decode(),
                         "base": m.group(1).decode() if m else None,
                         "src": m.group(2).decode() if m else None, "fragments": frags})
for name in ("json", "stream", "off/0"):
    s, b = get("/" + name, "360x800")
    out["passthrough"][name] = base64.b64encode(b).decode()
print(json.dumps(out))
"""


def _probe(ctx: Context, framework: str):
    key = ("probe", framework, ctx.quick)
    if key in ctx.cache:
        return ctx.cache[key]
    code = PROBE_DJANGO if framework == "django" else PROBE_FLASK
    plist = pages(ctx, 4)
    jobs = [[str(page_path(ctx, p)), b] for p in plist for b in (MOBILE, "1440x900")]
    with tempfile.TemporaryDirectory() as tmp:
        proc = subprocess.run([ctx.python, "-c", code, str(ctx.path("src").resolve()),
                               json.dumps(jobs), str(ctx.path("fonts")), tmp],
                              capture_output=True, cwd=ctx.root, timeout=1800)
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", "replace").strip().splitlines()
        raise EngineError(f"{framework} probe failed: {' / '.join(err[-2:])}")
    data = json.loads(proc.stdout.decode("utf-8"))
    ctx.cache[key] = (plist, jobs, data)
    return ctx.cache[key]


def _import_ok(ctx: Context, module: str) -> bool:
    proc = subprocess.run([ctx.python, "-c", f"import {module}"], capture_output=True)
    return proc.returncode == 0


def adapter_identical(ctx: Context, cid: str, framework: str) -> Result:
    plist, jobs, data = _probe(ctx, framework)
    good, bad = 0, []
    by_path = {str(page_path(ctx, p)): p for p in plist}
    for (path, bucket), got in zip(jobs, data["pages"]):
        p = by_path[path]
        extra = ()
        if got["base"] is not None:
            extra = ("--fragment-base", got["base"], "--loader-src", got["src"])
        want = engine_raw(ctx, "first-response", p, bucket, extra)
        if got["status"] == 200 and base64.b64decode(got["body"]) == want:
            good += 1
        else:
            bad.append(f"{p['id']} {bucket}: differs from the engine's first response")
    return _ratio(cid, good, len(jobs), 100, "responses", "\n".join(bad[:10]))


def adapter_fragments(ctx: Context, cid: str, framework: str) -> Result:
    plist, jobs, data = _probe(ctx, framework)
    by_path = {str(page_path(ctx, p)): p for p in plist}
    good = total = 0
    bad = []
    for (path, bucket), got in zip(jobs, data["pages"]):
        frags, _ = engine_json(ctx, "fragments", by_path[path], bucket)
        for fid, content in (frags.get("fragments") or {}).items():
            total += 1
            status, body = got["fragments"].get(fid, [0, ""])
            if status == 200 and base64.b64decode(body) == str(content).encode("utf-8"):
                good += 1
            elif len(bad) < 10:
                bad.append(f"{by_path[path]['id']} {bucket} fragment {fid}")
    if total == 0:
        return fail(cid, "100%", "no fragments to fetch")
    return _ratio(cid, good, total, 100, "fragments", "\n".join(bad))


def adapter_passthrough(ctx: Context, cid: str, framework: str) -> Result:
    plist, jobs, data = _probe(ctx, framework)
    pt = {k: base64.b64decode(v) for k, v in data["passthrough"].items()}
    want = {"json": b'{"a": 1}' if framework == "django" else None,
            "stream": b"<html><body>x</body></html>",
            "off/0": Path(jobs[0][0]).read_bytes()}
    bad = []
    for k, v in want.items():
        if k == "json":
            try:
                if json.loads(pt[k]) != {"a": 1}:
                    bad.append("json response changed")
            except json.JSONDecodeError:
                bad.append("json response changed")
        elif pt.get(k) != v:
            bad.append(f"{k} response changed")
    return verdict(cid, not bad, "3 of 3 unchanged", f"{3 - len(bad)} of 3", "\n".join(bad))


@check("S16.1", 16, "Extras installed", "django importable by the runner's interpreter",
       "yes")
def s16_1(ctx: Context) -> Result:
    good = _import_ok(ctx, "django")
    return verdict("S16.1", good, "yes", "yes" if good else "no",
                   "" if good else "run scripts/setup_offline.sh --extras")


@check("S16.2", 16, "Django: identical first response",
       "middleware response (header X-Foldline-Bucket) vs the engine's first-response with the "
       "same fragment base and loader src", "100% of responses", better="higher")
def s16_2(ctx: Context) -> Result:
    return adapter_identical(ctx, "S16.2", "django")


@check("S16.3", 16, "Django: fragments served exactly",
       "GET <data-base><fragment id> returns the engine's fragment bytes", "100% of fragments",
       better="higher")
def s16_3(ctx: Context) -> Result:
    return adapter_fragments(ctx, "S16.3", "django")


@check("S16.4", 16, "Django: pass-through",
       "JSON responses, streaming responses and X-Foldline: off are not changed", "3 of 3")
def s16_4(ctx: Context) -> Result:
    return adapter_passthrough(ctx, "S16.4", "django")


@check("S16.5", 16, "Django demo", "python examples/django_demo/manage.py check", "exit 0")
def s16_5(ctx: Context) -> Result:
    proc = subprocess.run([ctx.python, "examples/django_demo/manage.py", "check"], cwd=ctx.root,
                          capture_output=True, timeout=300)
    return verdict("S16.5", proc.returncode == 0, "exit 0", f"exit {proc.returncode}",
                   proc.stderr.decode("utf-8", "replace")[-300:])


manual("M16.1", 16, "Django demo in Chrome",
       "Run the demo (examples/django_demo/README.md), open it in Chrome, scroll to the end",
       "page complete, nothing jumps")


@check("S17.1", 17, "Extras installed", "flask and PIL importable by the runner's interpreter",
       "yes")
def s17_1(ctx: Context) -> Result:
    good = _import_ok(ctx, "flask") and _import_ok(ctx, "PIL")
    return verdict("S17.1", good, "yes", "yes" if good else "no",
                   "" if good else "run scripts/setup_offline.sh --extras")


@check("S17.2", 17, "Flask: identical first response",
       "extension response vs the engine's first-response", "100% of responses", better="higher")
def s17_2(ctx: Context) -> Result:
    return adapter_identical(ctx, "S17.2", "flask")


@check("S17.3", 17, "Flask: fragments served exactly", "as S16.3", "100% of fragments",
       better="higher")
def s17_3(ctx: Context) -> Result:
    return adapter_fragments(ctx, "S17.3", "flask")


@check("S17.4", 17, "Flask: pass-through", "as S16.4", "3 of 3")
def s17_4(ctx: Context) -> Result:
    return adapter_passthrough(ctx, "S17.4", "flask")


PROBE_IMAGES = r"""
import json, sys
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
for name, size, mode in (("a.png", (2000, 1333), "RGB"), ("b.jpg", (1000, 3000), "RGB"),
                         ("c.png", (500, 200), "RGBA")):
    Image.new(mode, size, (10, 120, 200)).save(src + "/" + name)
if len(sys.argv) > 3:
    res = {}
    for p in json.loads(sys.argv[3]):
        with Image.open(p) as im:
            res[p] = list(im.size)
    print(json.dumps(res))
"""


@check("S17.5", 17, "Image variants",
       "image-variants on 3 generated images (widths 360, 768, 1440): exact widths, heights "
       "within 1 px of the aspect ratio, no upscaling, files readable by Pillow", "100% of files",
       better="higher")
def s17_5(ctx: Context) -> Result:
    good = total = 0
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "src"
        src.mkdir()
        subprocess.run([ctx.python, "-c", PROBE_IMAGES, str(src), tmp], check=True)
        sizes = {"a.png": (2000, 1333), "b.jpg": (1000, 3000), "c.png": (500, 200)}
        for name, (w0, h0) in sizes.items():
            out = ctx.engine().json(["image-variants", str(src / name), "--widths",
                                     "360,768,1440", "--out", str(Path(tmp) / name), "--json"])
            vs = out.get("variants", [])
            expect = [w for w in (360, 768, 1440) if w <= w0]
            if sorted(v.get("width") for v in vs) != expect:
                bad.append(f"{name}: widths {[v.get('width') for v in vs]} vs {expect}")
            paths = [v.get("path") for v in vs]
            proc = subprocess.run([ctx.python, "-c", PROBE_IMAGES, str(src), tmp,
                                   json.dumps(paths)], capture_output=True)
            real = json.loads(proc.stdout or b"{}")
            for v in vs:
                total += 1
                w, h = real.get(v.get("path"), [None, None])
                if w == v["width"] and h is not None and abs(h - h0 * w / w0) <= 1:
                    good += 1
                else:
                    bad.append(f"{name}: {v.get('path')} is {w}x{h}")
    return _ratio("S17.5", good, total, 100, "files", "\n".join(bad[:10]))


@check("S17.6", 17, "Images without Pillow",
       "image-variants with site-packages disabled (python -S) exits 3 (unsupported)", "exit 3")
def s17_6(ctx: Context) -> Result:
    proc = subprocess.run([ctx.python, "-S", "-m", "foldline.cli", "image-variants", "x.png",
                           "--out", "x", "--json"], cwd=ctx.root, capture_output=True,
                          env={"PYTHONPATH": str(ctx.path("src")), "PYTHONIOENCODING": "utf-8",
                               "SYSTEMROOT": __import__("os").environ.get("SYSTEMROOT", "")})
    return verdict("S17.6", proc.returncode == 3, "exit 3", f"exit {proc.returncode}")


manual("M17.1", 17, "Flask demo in Chrome",
       "Run examples/flask_demo/app.py, open it in Chrome, scroll to the end",
       "page complete, nothing jumps")


# =========================================================================== sprint 18


@check("S18.1", 18, "Success criterion 1: fold agreement", "as S13.1, every page",
       ">= 95% in every bucket", better="higher", full_in_regression=True)
def s18_1(ctx: Context) -> Result:
    return crit_fold(ctx, "S18.1")


@check("S18.2", 18, "Success criterion 2: zero false deferrals", "as S13.2, every page", "0",
       zero_defect=True, full_in_regression=True)
def s18_2(ctx: Context) -> Result:
    return crit_false(ctx, "S18.2")


@check("S18.3", 18, "Success criterion 3: placeholder height error", "as S13.3, every page",
       "median <= 4 px, p95 <= 16 px", better="lower", full_in_regression=True)
def s18_3(ctx: Context) -> Result:
    return crit_height(ctx, "S18.3")


@check("S18.4", 18, "Success criterion 4: calculated CLS", "as S13.4, every page",
       "<= 0.01 for every page in every bucket", better="lower", full_in_regression=True)
def s18_4(ctx: Context) -> Result:
    return crit_cls(ctx, "S18.4")


@check("S18.5", 18, "Success criterion 5: payload", "as S14.1 plus S14.2, every page",
       "<= 0.40 on long pages; 0 above-fold elements missing", better="lower",
       full_in_regression=True)
def s18_5(ctx: Context) -> Result:
    a, b = s14_1(ctx), s14_2(ctx)
    return verdict("S18.5", a.status == "PASS" and b.status == "PASS", a.target,
                   f"{a.measured}; above-fold missing {b.measured}", a.detail + b.detail, a.value)


def runner_scorecard(ctx: Context) -> dict[str, float]:
    per = fold_totals(ctx)
    card = {}
    for b, v in per.items():
        card[f"final.fold_agreement.{b}"] = v["agree"] / v["total"] if v["total"] else 0.0
        card[f"final.cls_max.{b}"] = max(c for c, _ in v["cls"])
    errs = [e for v in per.values() for e in v["errs"]]
    card["final.false_deferrals"] = float(sum(len(v["fd"]) for v in per.values()))
    card["final.height_error.median"] = median(errs)
    card["final.height_error.p95"] = p95(errs)
    ratios = []
    for p in pages(ctx, 10**9):
        if is_long_page(fixture(ctx, p["id"], MOBILE)):
            first, _ = responses(ctx, p, MOBILE)
            ratios.append(len(first) / max(1, len(page_path(ctx, p).read_bytes())))
    card["final.payload_max"] = max(ratios) if ratios else 0.0
    return card


@check("S18.6", 18, "Benchmark agrees with the runner",
       "python harness/benchmark.py --json vs the runner's scorecard", "equal (1e-6)")
def s18_6(ctx: Context) -> Result:
    with tempfile.TemporaryDirectory() as tmp:
        code, data, err, secs = run_harness(ctx, "benchmark", [
            "--fixtures", str(ctx.path("fixtures")), "--pages", str(ctx.path("testpages")),
            "--out", tmp, "--json"], timeout=7200)
    if code != 0 or not isinstance(data, dict):
        return fail("S18.6", "equal", f"exit {code}", err[-300:])
    card = runner_scorecard(ctx)
    bad = [f"{k}: {data.get(k)} vs {v}" for k, v in card.items()
           if not isinstance(data.get(k), (int, float)) or abs(data[k] - v) > 1e-6]
    measured = f"{len(card) - len(bad)} of {len(card)}, {secs:.0f} s"
    return verdict("S18.6", not bad, "equal", measured,
                   "\n".join(bad))


@check("S18.7", 18, "Scorecard recorded",
       "'- RESULT final.<name> <value>' lines under ## Results in docs/success-criteria.md vs the "
       "runner", "equal (0.0005)")
def s18_7(ctx: Context) -> Result:
    card, rec = runner_scorecard(ctx), recorded_results(ctx)
    bad = [f"{k}: recorded {rec.get(k)} vs runner {v:.4f}" for k, v in card.items()
           if k not in rec or abs(rec[k] - v) > 0.0005]
    return verdict("S18.7", not bad, "equal", f"{len(card) - len(bad)} of {len(card)}",
                   "\n".join(bad))


@check("S18.8", 18, "Every page measured",
       "pages evaluated by the criteria = pages in the manifest (none dropped)", "all")
def s18_8(ctx: Context) -> Result:
    n = len(pages(ctx, 10**9))
    m = len(json.loads((ctx.path("testpages") / "manifest.json").read_text(encoding="utf-8"))
            ["pages"])
    return verdict("S18.8", n == m and n >= 30, "all (>= 30)", f"{n} of {m}")


@check("S18.9", 18, "End-to-end time (information)", "plan wall time over all pages and buckets",
       "reported")
def s18_9(ctx: Context) -> Result:
    times = [secs for *_, secs in plans(ctx, 10**9)]
    return Result("S18.9", INFO, "reported", f"total {sum(times):.1f} s, median "
                  f"{statistics.median(times):.2f} s, max {max(times):.2f} s")


# =========================================================================== sprint 19


def _build_wheel(ctx: Context, out: Path) -> tuple[int, str]:
    env = dict(__import__("os").environ, PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
    # --no-build-isolation: the build backend (setuptools, pinned in requirements/dev.txt) is
    # already installed, so the build needs no network
    proc = subprocess.run([ctx.python, "-m", "pip", "wheel", ".", "--no-deps", "--no-index",
                           "--no-build-isolation", "-w", str(out)],
                          cwd=ctx.root, capture_output=True, env=env, timeout=900)
    return proc.returncode, proc.stderr.decode("utf-8", "replace")[-400:]


def wheel(ctx: Context) -> Path:
    if "wheel" not in ctx.cache:
        tmp = tempfile.TemporaryDirectory()
        code, err = _build_wheel(ctx, Path(tmp.name))
        wheels = list(Path(tmp.name).glob("foldline-*.whl"))
        if code != 0 or not wheels:
            raise EngineError(f"offline wheel build failed: {err}")
        ctx.cache["wheel"] = (tmp, wheels[0])
    return ctx.cache["wheel"][1]


@check("S19.1", 19, "Offline wheel build",
       "pip wheel . --no-deps --no-index --no-build-isolation (PIP_NO_INDEX=1)",
       "one foldline wheel")
def s19_1(ctx: Context) -> Result:
    w = wheel(ctx)
    return verdict("S19.1", True, "one wheel", w.name)


@check("S19.2", 19, "Wheel contents",
       "every core subpackage and static/foldline.js; "
       "no tests, fixtures or third_party",
       "all present, nothing extra")
def s19_2(ctx: Context) -> Result:
    names = zipfile.ZipFile(wheel(ctx)).namelist()
    need = ["foldline/__init__.py", "foldline/cli.py", "foldline/static/foldline.js"] + [
        f"foldline/{p}/__init__.py" for p in ("html", "css", "fonts", "layout", "fold", "cache",
                                              "images", "adapters")]
    missing = [n for n in need if n not in names]
    extra = [n for n in names if n.split("/")[0] in ("tests", "fixtures", "third_party",
                                                      "wheelhouse", "testpages", "acceptance")]
    return verdict("S19.2", not missing and not extra, "complete", f"{len(names)} files",
                   f"missing {missing[:5]} extra {extra[:5]}" if missing or extra else "")


@check("S19.3", 19, "Wheel installs and runs offline",
       "fresh venv, pip install --no-index the wheel, then 'foldline plan' on 3 pages equals the "
       "source tree's plan", "3 of 3")
def s19_3(ctx: Context) -> Result:
    good, bad = 0, []
    with tempfile.TemporaryDirectory() as tmp:
        venv.create(tmp, with_pip=True)
        py = Path(tmp) / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        proc = subprocess.run([str(py), "-m", "pip", "install", "--no-index", str(wheel(ctx))],
                              capture_output=True)
        if proc.returncode != 0:
            return fail("S19.3", "3 of 3", "install failed",
                        proc.stderr.decode("utf-8", "replace")[-300:])
        for p in pages(ctx, 3)[:3]:
            run = subprocess.run([str(py), "-m", "foldline.cli", "plan", str(page_path(ctx, p)),
                                  *fonts_args(ctx), "--bucket", MOBILE, "--json"],
                                 capture_output=True, cwd=tmp)
            src, _ = engine_json(ctx, "plan", p, MOBILE)
            try:
                inst = json.loads(run.stdout.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                inst = None
            if run.returncode == 0 and _strip(inst) == _strip(src):
                good += 1
            else:
                bad.append(p["id"])
    return verdict("S19.3", good == 3, "3 of 3", f"{good} of 3", "\n".join(bad))


@check("S19.4", 19, "No stubs left", "AST scan of src/foldline for 'raise NotImplementedError'",
       "0")
def s19_4(ctx: Context) -> Result:
    hits = []
    for path in sorted((ctx.path("src") / "foldline").rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Raise) and node.exc is not None:
                exc = node.exc.func if isinstance(node.exc, ast.Call) else node.exc
                if getattr(exc, "id", None) == "NotImplementedError":
                    hits.append(f"{path.relative_to(ctx.path('src')).as_posix()}:{node.lineno}")
    return verdict("S19.4", not hits, "0", str(len(hits)), "\n".join(hits[:15]))


@check("S19.5", 19, "Final scorecard still recorded", "as S18.7, on the final commit",
       "equal (0.0005)", full_in_regression=True)
def s19_5(ctx: Context) -> Result:
    r = s18_7(ctx)
    r.id = "S19.5"
    return r


manual("M19.1", 19, "README is honest",
       "Read README.md: the status section matches the final runner output", "yes")
manual("M19.2", 19, "Work moved off the machine",
       "Follow docs/workflow.md 'Moving work off the offline machine'; clone the bundle elsewhere",
       "all tags present")

