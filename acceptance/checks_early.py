"""Per-sprint checks, sprints 0-8. PROTECTED FILE."""

from __future__ import annotations

import ast
import copy
import json
import random
import re
import shutil
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

from acceptance import gen, suites
from acceptance.core import (
    BUCKETS,
    INFO,
    MOBILE,
    Context,
    EngineError,
    EngineUnsupported,
    Result,
    check,
    fail,
    manual,
    pct,
    sha256_file,
    verdict,
)
from acceptance.fontread import FontReadError, read_font
from acceptance.helpers import (
    engine_json,
    fixture,
    font_files,
    fonts_args,
    golden,
    golden_page,
    not_js_dom,
    oracle_plan,
    page_path,
    pages,
    planted_deltas,
    planted_flips,
    run_harness,
    write_json,
)
from acceptance.metrics import above_fold, calculated_cls, fold_stats, is_long_page, median, p95
from acceptance.metrics import placeholder_errors as ph_errors
from acceptance.refs import (
    CASCADE_PROPS,
    RefError,
    counted_elements,
    fixture_errors,
    golden_errors,
    load_manifest,
    manifest_errors,
    page_categories,
)

MIN_CATEGORIES = {
    "text": 3, "image-grid": 2, "flex": 3, "mixed-fonts": 2, "nested": 2, "django-admin": 3,
    "template-site": 3, "golden": 5, "unsupported-grid": 1, "unsupported-float": 1,
    "unsupported-js": 1,
}


def _ratio(cid, passed, total, target_pct, label="cases", detail=""):
    p = pct(passed, total)
    return verdict(cid, total > 0 and p >= target_pct, f">= {target_pct:g}% of {label}",
                   f"{p:.2f}% ({passed}/{total})", detail, p)


# =========================================================================== sprint 0


@check("S0.1", 0, "Test pages", "pages in testpages/manifest.json whose file exists", ">= 30",
       better="higher")
def s0_1(ctx: Context) -> Result:
    m = load_manifest(ctx.path("testpages"))
    n = sum(1 for p in m["pages"] if (ctx.path("testpages") / str(p.get("file", ""))).is_file())
    return verdict("S0.1", n >= 30, ">= 30 pages", f"{n} pages", value=float(n))


@check("S0.2", 0, "Manifest and licenses",
       "every page listed once, allowed license, origin recorded, UTF-8, no unlisted pages",
       "0 problems")
def s0_2(ctx: Context) -> Result:
    errs = manifest_errors(load_manifest(ctx.path("testpages")), ctx.path("testpages"))
    return verdict("S0.2", not errs, "0 problems", f"{len(errs)} problems", "\n".join(errs[:20]))


@check("S0.3", 0, "Page coverage",
       "pages per category (manifest) and long pages (mobile height >= 2 viewports)",
       "every minimum met; >= 10 long pages")
def s0_3(ctx: Context) -> Result:
    m = load_manifest(ctx.path("testpages"))
    counts = {c: 0 for c in MIN_CATEGORIES}
    long_pages = 0
    for p in m["pages"]:
        for c in page_categories(p):
            if c in counts:
                counts[c] += 1
        try:
            long_pages += is_long_page(fixture(ctx, p["id"], MOBILE))
        except RefError:
            pass
    short = [f"{c}: {counts[c]}/{n}" for c, n in MIN_CATEGORIES.items() if counts[c] < n]
    if long_pages < 10:
        short.append(f"long pages: {long_pages}/10")
    measured = ", ".join(f"{c} {counts[c]}" for c in MIN_CATEGORIES) + f", long {long_pages}"
    return verdict("S0.3", not short, "every minimum met", measured,
                   "missing: " + "; ".join(short) if short else "")


@check("S0.4", 0, "Fixtures complete and valid",
       "fixtures/<page>/<bucket>.json for every page and bucket, schema-validated by the runner",
       "100% of page x bucket")
def s0_4(ctx: Context) -> Result:
    m = load_manifest(ctx.path("testpages"))
    good, total, errs = 0, 0, []
    for p in m["pages"]:
        for b in BUCKETS:
            total += 1
            try:
                fixture(ctx, p["id"], b)
                good += 1
            except RefError as exc:
                errs.append(str(exc))
    return _ratio("S0.4", good, total, 100, "page x bucket", "\n".join(errs[:15]))


@check("S0.5", 0, "Fixtures match the pages", "fixture page_sha256 equals sha256 of the page file",
       "100%")
def s0_5(ctx: Context) -> Result:
    good, total, errs = 0, 0, []
    for p in pages(ctx, 5):
        digest = sha256_file(page_path(ctx, p))
        for b in BUCKETS:
            total += 1
            try:
                if fixture(ctx, p["id"], b)["page_sha256"] == digest:
                    good += 1
                else:
                    errs.append(f"{p['id']} {b}: page changed after capture")
            except RefError as exc:
                errs.append(str(exc))
    return _ratio("S0.5", good, total, 100, "fixtures", "\n".join(errs[:15]))


@check("S0.6", 0, "One Chromium and Playwright version",
       "chromium_version and playwright_version across all fixtures", "exactly one of each")
def s0_6(ctx: Context) -> Result:
    chrome, pw = set(), set()
    for p in pages(ctx, 5):
        for b in BUCKETS:
            fx = fixture(ctx, p["id"], b)
            chrome.add(fx["chromium_version"])
            pw.add(fx["playwright_version"])
    return verdict("S0.6", len(chrome) == 1 and len(pw) == 1, "one version each",
                   f"Chromium {sorted(chrome)}, Playwright {sorted(pw)}")


@check("S0.7", 0, "Bundled font",
       "fonts/ has >= 1 .ttf/.otf plus a license file; the runner's reader reads it; fixtures "
       "were captured with exactly these font files (sha256)", "all true")
def s0_7(ctx: Context) -> Result:
    files = font_files(ctx)
    d = ctx.path("fonts")
    licenses = [p for p in d.iterdir() if re.match(r"(OFL|LICEN[CS]E)", p.name, re.I)]
    problems, notes = [], []
    if not licenses:
        problems.append("no license file (OFL.txt or LICENSE*) in fonts/")
    shas = {}
    for f in files:
        shas[f.name] = sha256_file(f)
        try:
            t = read_font(f.read_bytes())
            notes.append(f"{f.name}: {t.num_glyphs} glyphs, {len(t.kern)} kern pairs, "
                         f"tables {','.join(t.tables)}; {t.kern_note}")
        except FontReadError as exc:
            problems.append(f"{f.name}: {exc}")
    for p in pages(ctx, 3):
        fc = fixture(ctx, p["id"], MOBILE)["font_config"]["fonts"]
        cap = {Path(x.get("file", "")).name: x.get("sha256") for x in fc}
        if cap != shas:
            problems.append(f"{p['id']}: fixture fonts {cap} differ from fonts/ {shas}")
            break
    return verdict("S0.7", not problems, "font + license, same as captured",
                   f"{len(files)} font files, {len(licenses)} license files",
                   "\n".join(problems + notes))


def _sums(directory: Path) -> tuple[int, list[str]]:
    sums = directory / "SHA256SUMS"
    if not sums.is_file():
        return 0, [f"{sums.as_posix()} missing"]
    bad, n = [], 0
    for line in sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, name = line.split(None, 1)
        n += 1
        path = directory / name.strip().lstrip("*")
        if not path.is_file() or sha256_file(path) != digest:
            bad.append(f"{name.strip()}: missing or changed")
    return n, bad


@check("S0.8", 0, "Packed files intact", "third_party/SHA256SUMS", "0 mismatches")
def s0_8(ctx: Context) -> Result:
    n, bad = _sums(ctx.path("third_party"))
    return verdict("S0.8", not bad and n > 0, "0 mismatches",
                   f"{len(bad)} mismatches in {n} files", "\n".join(bad[:15]))


@check("S0.9", 0, "Capture script implemented",
       "tools/capture_fixtures.py: --help works, imports playwright, never imports foldline, "
       "no 'not implemented'", "all true")
def s0_9(ctx: Context) -> Result:
    path = ctx.root / "tools" / "capture_fixtures.py"
    problems = []
    if subprocess.run([ctx.python, str(path), "--help"], capture_output=True).returncode != 0:
        problems.append("--help fails")
    text = path.read_text(encoding="utf-8")
    mods = set()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module.split(".")[0])
    if "playwright" not in mods:
        problems.append("does not import playwright")
    if "foldline" in mods:
        problems.append("imports foldline (the reference must not depend on the engine)")
    if "not implemented" in text:
        problems.append("still contains the stub")
    return verdict("S0.9", not problems, "implemented", "ok" if not problems else "incomplete",
                   "\n".join(problems))


NETWORK_RE = re.compile(
    r"""(?:\bsrc\s*=\s*["']?\s*(?:https?:)?//|<link\b[^>]*href\s*=\s*["']?\s*(?:https?:)?//"""
    r"""|url\(\s*["']?\s*(?:https?:)?//|@import\s+["']\s*(?:https?:)?//)""",
    re.I,
)


@check("S0.10", 0, "Pages work offline",
       "no page loads a resource from the network (src=, <link href>, url(), @import)",
       "0 pages")
def s0_10(ctx: Context) -> Result:
    bad = []
    for p in pages(ctx, 10**9):
        if NETWORK_RE.search(page_path(ctx, p).read_text(encoding="utf-8", errors="replace")):
            bad.append(p["id"])
    return verdict("S0.10", not bad, "0 pages", f"{len(bad)} pages", "\n".join(bad[:15]))


manual("M0.1", 0, "Page list approved",
       "Read testpages/manifest.json in the editor: every page is one you are allowed to use",
       "approved")
manual("M0.2", 0, "Fixtures look right",
       "scripts/try_page.sh PAGE 360x800 for 3 pages; open the HTML file in Chrome; the green "
       "boxes sit on the page's elements", "3 of 3 look right")
manual("M0.3", 0, "Capture is repeatable",
       "python tools/capture_fixtures.py --check-determinism --page PAGE for 3 pages",
       "DETERMINISTIC")
manual("M0.4", 0, "Font license read",
       "Open the license file in fonts/; it is the SIL Open Font License (or equally permissive)",
       "yes")
manual("M0.5", 0, "References frozen",
       "After committing: git tag -a acceptance-v2 -m 'Fixtures frozen' and add the RETAG line "
       "to docs/decisions.md (docs/workflow.md)", "tag exists")


# =========================================================================== sprint 1


def _one_fixture(ctx: Context):
    page = pages(ctx, 1)[0]
    return page, fixture(ctx, page["id"], MOBILE)


@check("S1.1", 1, "Harness validates the real fixtures",
       "python harness/compare.py validate fixtures --json; runner validates too", "exit 0, valid")
def s1_1(ctx: Context) -> Result:
    for p in pages(ctx, 10**9):
        for b in BUCKETS:
            fixture(ctx, p["id"], b)  # runner's own validation first
    code, data, err, secs = run_harness(ctx, "compare", ["validate", str(ctx.path("fixtures")),
                                                        "--json"])
    good = code == 0 and isinstance(data, dict) and data.get("valid") is True
    return verdict("S1.1", good, "exit 0 and valid", f"exit {code}, {secs:.1f}s",
                   "" if good else (err[-400:] or json.dumps(data)[:400]))


def _plant_fixture_errors(fx):
    els = counted_elements(fx)
    a, b, c, d = (els[len(els) * k // 5]["id"] for k in (1, 2, 3, 4))
    out = []
    f1 = copy.deepcopy(fx)
    next(e for e in f1["elements"] if e["id"] == a)["box"].pop("height")
    out.append(("missing height", f1, a))
    f2 = copy.deepcopy(fx)
    dup = next(e for e in f2["elements"] if e["id"] == c)
    f2["elements"].insert(f2["elements"].index(dup) + 1, copy.deepcopy(dup))
    out.append(("duplicate id", f2, c))
    f3 = copy.deepcopy(fx)
    next(e for e in f3["elements"] if e["id"] == d)["box"]["width"] = -12.0
    out.append(("negative width", f3, d))
    _ = b
    return out


@check("S1.2", 1, "Planted fixture errors found",
       "3 corrupted copies of a fixture (missing height, duplicate id, negative width): "
       "validate must fail and name the right element; the clean copy must pass", "3 of 3")
def s1_2(ctx: Context) -> Result:
    page, fx = _one_fixture(ctx)
    found, notes = 0, []
    with tempfile.TemporaryDirectory() as tmp:
        clean = Path(tmp) / "clean"
        write_json(clean / page["id"] / f"{MOBILE}.json", fx)
        code, _, _, _ = run_harness(ctx, "compare", ["validate", str(clean), "--json"])
        if code != 0:
            notes.append("the clean copy was reported invalid")
        for i, (what, bad, eid) in enumerate(_plant_fixture_errors(fx)):
            d = Path(tmp) / f"bad{i}"
            write_json(d / page["id"] / f"{MOBILE}.json", bad)
            assert fixture_errors(bad, page["id"], MOBILE), "runner missed its own planted error"
            code, data, err, _ = run_harness(ctx, "compare", ["validate", str(d), "--json"])
            named = isinstance(data, dict) and any(
                isinstance(e, dict) and e.get("element") == eid for e in data.get("errors", [])
            )
            if code == 1 and named and "Traceback" not in err:
                found += 1
            else:
                notes.append(f"{what} at {eid}: exit {code}, element named: {named}")
    good = found == 3 and not notes
    return verdict("S1.2", good, "3 of 3 found, clean passes", f"{found} of 3",
                   "\n".join(notes), float(found))


@check("S1.3", 1, "Planted box errors found",
       "layout copied from a fixture with height +7.25 px, y +3.5 px and one element removed: "
       "compare.py boxes must report exactly those 3, with the right size", "3 of 3, nothing else")
def s1_3(ctx: Context) -> Result:
    page, fx = _one_fixture(ctx)
    els = counted_elements(fx)
    a, b, c = (els[len(els) * k // 4]["id"] for k in (1, 2, 3))
    layout = {"format": 1, "page": page["id"], "bucket": MOBILE, "viewport": fx["viewport"],
              "document_height": fx["document"]["scroll_height"], "elements": []}
    for el in fx["elements"]:
        if el["id"] == c:
            continue
        box = copy.deepcopy(el["box"])
        if el["id"] == a:
            box["height"] += 7.25
        if el["id"] == b:
            box["y"] += 3.5
        layout["elements"].append({"id": el["id"], "tag": el["tag"], "box": box,
                                   "predictable": True, "reason": None, "src_start": None})
    with tempfile.TemporaryDirectory() as tmp:
        fdir, ldir = Path(tmp) / "fx", Path(tmp) / "lay"
        write_json(fdir / page["id"] / f"{MOBILE}.json", fx)
        write_json(ldir / page["id"] / f"{MOBILE}.json", layout)
        code, data, err, _ = run_harness(ctx, "compare", ["boxes", "--fixtures", str(fdir),
                                                         "--layouts", str(ldir), "--json"])
    diffs = data.get("diffs", []) if isinstance(data, dict) else []
    got = {(d.get("element"), d.get("field")): d for d in diffs if isinstance(d, dict)}
    want = {(a, "height"): 7.25, (b, "y"): 3.5, (c, "missing"): None}
    hits = 0
    for key, size in want.items():
        d = got.get(key)
        if d is not None and (size is None or abs(abs(float(d.get("diff", 0))) - size) <= 0.01):
            hits += 1
    extra = [k for k in got if k not in want]
    good = code == 0 and hits == 3 and not extra
    return verdict("S1.3", good, "3 of 3, nothing else", f"{hits} of 3, {len(extra)} extra",
                   "" if good else (f"exit {code}; extra: {extra[:5]}; " + err[-300:]),
                   float(hits))


def _oracle_dirs(ctx: Context, tmp: Path, page_list, with_deltas: bool):
    expected = {}
    for p in page_list:
        for b in BUCKETS:
            fx = fixture(ctx, p["id"], b)
            plan = oracle_plan(fx, planted_flips(fx))
            if with_deltas:
                plan = oracle_plan(fx, planted_flips(fx), planted_deltas(plan))
            write_json(tmp / p["id"] / f"{b}.json", plan)
            expected[(p["id"], b)] = (fx, plan)
    return expected


def _runner_fold(expected):
    per = {b: {"agree": 0, "total": 0, "fd": set(), "errs": []} for b in BUCKETS}
    for (pid, b), (fx, plan) in expected.items():
        s = fold_stats(fx, plan)
        per[b]["agree"] += s["agree"]
        per[b]["total"] += s["total"]
        per[b]["fd"] |= {(pid, e) for e in s["false_deferrals"]}
        per[b]["errs"] += [e for _, e in ph_errors(fx, plan)]
    return per


def _harness_fold(ctx: Context, plans_dir: Path):
    code, data, err, secs = run_harness(ctx, "compare", ["fold", "--fixtures",
                                                        str(ctx.path("fixtures")), "--plans",
                                                        str(plans_dir), "--json"])
    if code != 0 or not isinstance(data, dict) or "per_bucket" not in data:
        raise EngineError(f"compare.py fold failed: exit {code} {err[-300:]}")
    return data["per_bucket"], secs


@check("S1.4", 1, "Fold agreement agrees with the runner",
       "plans built from the fixtures with planted wrong decisions; compare.py fold vs the "
       "runner's own computation, per bucket", "equal (1e-9); same false deferrals")
def s1_4(ctx: Context) -> Result:
    with tempfile.TemporaryDirectory() as tmp:
        exp = _oracle_dirs(ctx, Path(tmp), pages(ctx, 3), False)
        hb, _ = _harness_fold(ctx, Path(tmp))
    mine = _runner_fold(exp)
    bad = []
    for b, m in mine.items():
        h = hb.get(b, {})
        agree = m["agree"] / m["total"] if m["total"] else 0.0
        hfd = {(x.get("page"), x.get("element")) for x in h.get("false_deferrals", [])}
        if abs(float(h.get("fold_agreement", -1)) - agree) > 1e-9:
            bad.append(f"{b}: harness {h.get('fold_agreement')} vs runner {agree}")
        if h.get("elements") != m["total"]:
            bad.append(f"{b}: harness counts {h.get('elements')} elements, runner {m['total']}")
        if hfd != m["fd"]:
            bad.append(f"{b}: false deferrals differ ({len(hfd)} vs {len(m['fd'])})")
    return verdict("S1.4", not bad, "equal", "equal" if not bad else f"{len(bad)} differences",
                   "\n".join(bad))


@check("S1.5", 1, "Height error agrees with the runner",
       "placeholder heights with planted errors; compare.py fold median, p95 and n vs the runner",
       "equal (1e-6)")
def s1_5(ctx: Context) -> Result:
    with tempfile.TemporaryDirectory() as tmp:
        exp = _oracle_dirs(ctx, Path(tmp), pages(ctx, 3), True)
        hb, _ = _harness_fold(ctx, Path(tmp))
    bad = []
    for b, m in _runner_fold(exp).items():
        he = hb.get(b, {}).get("height_error", {})
        want = (median(m["errs"]), p95(m["errs"]), len(m["errs"]))
        got = (he.get("median"), he.get("p95"), he.get("n"))
        if got[2] != want[2] or any(
            not isinstance(g, (int, float)) or abs(g - w) > 1e-6 for g, w in zip(got[:2], want[:2])
        ):
            bad.append(f"{b}: harness {got} vs runner {want}")
    return verdict("S1.5", not bad, "equal", "equal" if not bad else f"{len(bad)} differences",
                   "\n".join(bad))


@check("S1.6", 1, "Harness speed", "compare.py fold over every page and bucket (wall time)",
       "<= 60 s", better="lower")
def s1_6(ctx: Context) -> Result:
    with tempfile.TemporaryDirectory() as tmp:
        _oracle_dirs(ctx, Path(tmp), pages(ctx, 10**9), False)
        _, secs = _harness_fold(ctx, Path(tmp))
    return verdict("S1.6", secs <= 60, "<= 60 s", f"{secs:.1f} s", value=secs)


def _mutate_fixture(fx, rng: random.Random):
    f = copy.deepcopy(fx)
    els = f["elements"]
    el = rng.choice(els[1:]) if len(els) > 1 else els[0]
    op = rng.randrange(9)
    if op == 0 and el.get("box"):
        el["box"].pop(rng.choice(["x", "y", "width", "height"]))
    elif op == 1 and el.get("box"):
        el["box"]["height"] = "tall"
    elif op == 2:
        el["id"] = rng.choice(els)["id"]
    elif op == 3 and el.get("box"):
        el["box"]["width"] = -1.0
    elif op == 4 and el.get("style"):
        el["style"].pop(rng.choice(list(el["style"])))
    elif op == 5:
        f.pop(rng.choice(["format", "viewport", "elements", "page_sha256", "document"]))
    elif op == 6:
        el["id"] = re.sub(r"\[(\d+)\]$", lambda m: f"[{int(m.group(1)) + 7}]", el["id"])
    elif op == 7:
        return json.dumps(f)[: rng.randrange(10, 2000)]
    return f


@check("S1.7", 1, "Harness robustness on generated fixtures",
       "50 mutated fixtures (seed from the commit): validate never crashes and agrees with the "
       "runner's verdict on every file", "50 of 50", zero_defect=True)
def s1_7(ctx: Context) -> Result:
    rng = random.Random(ctx.seed("S1.7", True))
    _, fx = _one_fixture(ctx)
    n = 10 if ctx.quick else 50
    expect = {}
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(n):
            pid = f"mut{i:02d}"
            base = dict(copy.deepcopy(fx), page=pid)
            m = base if rng.random() < 0.2 else _mutate_fixture(base, rng)
            path = Path(tmp) / pid / f"{MOBILE}.json"
            path.parent.mkdir(parents=True)
            if isinstance(m, str):
                path.write_text(m, encoding="utf-8")
                expect[f"{pid}/{MOBILE}.json"] = False
            else:
                path.write_text(json.dumps(m), encoding="utf-8")
                expect[f"{pid}/{MOBILE}.json"] = not fixture_errors(m, pid, MOBILE)
        code, data, err, _ = run_harness(ctx, "compare", ["validate", tmp, "--json"])
    if "Traceback" in err or code not in (0, 1) or not isinstance(data, dict):
        return fail("S1.7", f"{n} of {n}", "crash", err[-400:])
    flagged = {str(e.get("file", "")).replace("\\", "/") for e in data.get("errors", [])
               if isinstance(e, dict)}
    agree = sum(1 for f, valid in expect.items() if (f not in flagged) == valid)
    return verdict("S1.7", agree == n, f"{n} of {n}", f"{agree} of {n}", value=float(agree))


manual("M1.1", 1, "Planted errors visible",
       "scripts/try_page.sh PAGE 360x800 --demo-planted; open the file in Chrome", "3 red boxes")


# =========================================================================== sprint 2


@check("S2.1", 2, "Calculated CLS agrees with the runner",
       "plans with planted placeholder errors; harness/shift.py vs the runner, every page/bucket",
       "equal (1e-6)")
def s2_1(ctx: Context) -> Result:
    with tempfile.TemporaryDirectory() as tmp:
        exp = _oracle_dirs(ctx, Path(tmp), pages(ctx, 3), True)
        code, data, err, _ = run_harness(ctx, "shift", ["--fixtures", str(ctx.path("fixtures")),
                                                       "--plans", tmp, "--json"])
    if code != 0 or not isinstance(data, dict):
        return fail("S2.1", "equal", f"exit {code}", err[-300:])
    bad = []
    for (pid, b), (fx, plan) in exp.items():
        got = data.get("pages", {}).get(pid, {}).get(b)
        want = calculated_cls(fx, plan)
        if not isinstance(got, (int, float)) or abs(got - want) > 1e-6:
            bad.append(f"{pid} {b}: harness {got} vs runner {want:.6f}")
    return verdict("S2.1", not bad, "equal", f"{len(exp) - len(bad)} of {len(exp)} equal",
                   "\n".join(bad[:10]))


@check("S2.2", 2, "Payload numbers agree with the runner",
       "first responses of known length; harness/payload.py bytes, ratio and long-page flag",
       "equal")
def s2_2(ctx: Context) -> Result:
    exp = {}
    with tempfile.TemporaryDirectory() as tmp:
        for p in pages(ctx, 3):
            full = page_path(ctx, p).read_bytes()
            first = full[: len(full) // 3]
            out = Path(tmp) / p["id"] / f"{MOBILE}.html"
            out.parent.mkdir(parents=True)
            out.write_bytes(first)
            exp[p["id"]] = (len(first), len(full), is_long_page(fixture(ctx, p["id"], MOBILE)))
        code, data, err, _ = run_harness(ctx, "payload", [
            "--pages", str(ctx.path("testpages")), "--first-responses", tmp,
            "--fixtures", str(ctx.path("fixtures")), "--json"])
    if code != 0 or not isinstance(data, dict):
        return fail("S2.2", "equal", f"exit {code}", err[-300:])
    bad = []
    for pid, (fb, full, long_) in exp.items():
        g = data.get("pages", {}).get(pid, {})
        if (g.get("first_bytes"), g.get("full_bytes"), g.get("long_page")) != (fb, full, long_) or \
                abs(float(g.get("ratio", -1)) - fb / full) > 1e-9:
            bad.append(f"{pid}: harness {g} vs runner {(fb, full, long_)}")
    return verdict("S2.2", not bad, "equal", f"{len(exp) - len(bad)} of {len(exp)} equal",
                   "\n".join(bad))


@check("S2.3", 2, "Golden expectations complete",
       "references/golden/*.json: >= 5 pages (>= 3 'block', >= 1 'inline', >= 1 'flex'), "
       "valid, a 'why' for every box, every rendered body element covered", "all true")
def s2_3(ctx: Context) -> Result:
    g = golden(ctx)
    problems = []
    reqs = {"block": 0, "inline": 0, "flex": 0}
    for name, obj in g.items():
        problems += golden_errors(name, obj)
        r = set(obj.get("requires", []))
        if r == {"block"}:
            reqs["block"] += 1
        if "inline" in r:
            reqs["inline"] += 1
        if "flex" in r:
            reqs["flex"] += 1
        try:
            golden_page(ctx, name)
            for b in BUCKETS:
                want = {e["id"] for e in counted_elements(fixture(ctx, f"golden/{name}", b))}
                have = {e.get("id") for e in obj["buckets"][b]["elements"]}
                if want - have:
                    problems.append(f"{name}/{b}: {len(want - have)} elements not covered")
        except (RefError, KeyError) as exc:
            problems.append(f"{name}: {exc}")
    if len(g) < 5 or reqs["block"] < 3 or not reqs["inline"] or not reqs["flex"]:
        problems.append(f"need >= 5 pages (block 3, inline 1, flex 1); have {len(g)} {reqs}")
    return verdict("S2.3", not problems, "complete", f"{len(g)} golden pages",
                   "\n".join(problems[:20]))


def golden_vs(ctx: Context, boxes_for) -> tuple[float, list[str], int]:
    """Max abs difference between golden expectations and boxes_for(name, bucket)."""
    worst, notes, n = 0.0, [], 0
    for name, obj in golden(ctx).items():
        for b in BUCKETS:
            got = boxes_for(name, b)
            for el in obj["buckets"][b]["elements"]:
                n += 1
                box = got.get(el["id"])
                if box is None:
                    worst = max(worst, float("inf"))
                    notes.append(f"{name} {b} {el['id']}: missing")
                    continue
                d = max(abs(float(box[k]) - float(el["box"][k]))
                        for k in ("x", "y", "width", "height"))
                if d > worst:
                    worst = d
                if d > 0.01:
                    notes.append(f"{name} {b} {el['id']}: off by {d:.3f}px")
    return worst, notes, n


@check("S2.4", 2, "Golden expectations agree with Chromium",
       "every hand-computed box vs the Chromium fixture of the same golden page",
       "max difference <= 1.0 px", better="lower")
def s2_4(ctx: Context) -> Result:
    def ref(name, b):
        return {e["id"]: e["box"] for e in fixture(ctx, f"golden/{name}", b)["elements"]
                if e["box"]}
    worst, notes, n = golden_vs(ctx, ref)
    return verdict("S2.4", n > 0 and worst <= 1.0, "<= 1.0 px", f"max {worst:.3f} px over {n}",
                   "\n".join(notes[:15]), worst)


def baseline_numbers(ctx: Context) -> dict[str, float]:
    out = {}
    for b in BUCKETS:
        agree = total = 0
        for p in pages(ctx, 10**9):
            fx = fixture(ctx, p["id"], b)
            vh = fx["viewport"]["height"]
            for el in counted_elements(fx):
                total += 1
                agree += above_fold(el["box"], vh)
        out[f"baseline.fold_agreement.{b}"] = agree / total if total else 0.0
    return out


RESULT_RE = re.compile(r"^- RESULT (\S+) (-?\d+(?:\.\d+)?)\s*$")


def recorded_results(ctx: Context) -> dict[str, float]:
    text = ctx.path("success").read_text(encoding="utf-8")
    _, _, results = text.partition("\n## Results")
    out = {}
    for line in results.splitlines():
        m = RESULT_RE.match(line.strip())
        if m:
            out[m.group(1)] = float(m.group(2))
    return out


@check("S2.5", 2, "Baseline predictor",
       "harness/baseline.py writes a plan per page and bucket; all valid; nothing deferred",
       "100% of page x bucket")
def s2_5(ctx: Context) -> Result:
    from acceptance.refs import plan_errors

    good, total, notes = 0, 0, []
    with tempfile.TemporaryDirectory() as tmp:
        code, _, err, _ = run_harness(ctx, "baseline", ["--fixtures", str(ctx.path("fixtures")),
                                                       "--pages", str(ctx.path("testpages")),
                                                       "--out", tmp, "--json"])
        if code != 0:
            return fail("S2.5", "100%", f"exit {code}", err[-300:])
        for p in pages(ctx, 10**9):
            for b in BUCKETS:
                total += 1
                path = Path(tmp) / p["id"] / f"{b}.json"
                try:
                    plan = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    notes.append(f"{p['id']} {b}: missing")
                    continue
                errs = plan_errors(plan, b)
                if errs or any(e["decision"] == "defer" for e in plan["elements"]):
                    notes.append(f"{p['id']} {b}: {errs[:1] or 'defers something'}")
                else:
                    good += 1
    return _ratio("S2.5", good, total, 100, "page x bucket", "\n".join(notes[:10]))


@check("S2.6", 2, "Baseline numbers recorded",
       "'- RESULT baseline.fold_agreement.<bucket> <value>' lines under ## Results in "
       "docs/success-criteria.md vs the runner's own numbers", "equal (0.0005)")
def s2_6(ctx: Context) -> Result:
    mine, rec = baseline_numbers(ctx), recorded_results(ctx)
    bad = [f"{k}: recorded {rec.get(k)} vs runner {v:.4f}" for k, v in mine.items()
           if k not in rec or abs(rec[k] - v) > 0.0005]
    return verdict("S2.6", not bad, "equal", "; ".join(f"{k.split('.')[-1]} {v:.4f}"
                                                         for k, v in mine.items()),
                   "\n".join(bad))


manual("M2.1", 2, "Golden pages look right",
       "scripts/try_page.sh golden/<name> 768x1024 for 2 golden pages; open in Chrome",
       "boxes match")
manual("M2.2", 2, "Derivations make sense",
       "Read the 'why' of 5 boxes in references/golden/*.json; ask Claude Code to explain one",
       "plausible")


# =========================================================================== sprint 3

TOKEN_KINDS = {"DOCTYPE", "StartTag", "EndTag", "Comment", "Character"}


@check("S3.1", 3, "html5lib tokenizer tests",
       "every test x initial state in third_party/html5lib-tests/tokenizer via tokenize-batch; "
       "tokens compared after merging adjacent characters", "100% of cases", better="higher")
def s3_1(ctx: Context) -> Result:
    cases = ctx.scaled(suites.load_tokenizer_tests(
        ctx.path("third_party") / "html5lib-tests" / "tokenizer"), 700)
    items = [{"input": c["input"], "initial_state": c["initial_state"],
              "last_start_tag": c["last_start_tag"]} for c in cases]
    outs = ctx.engine().batch(["tokenize-batch", "--json"], items)
    good, bad = 0, []
    for c, o in zip(cases, outs):
        got = suites.normalize_tokens(o.get("output")) if isinstance(o, dict) else None
        if got == c["expected"]:
            good += 1
        elif len(bad) < 10:
            bad.append(c["name"])
    return _ratio("S3.1", good, len(cases), 100, "cases", "\n".join(bad))


@check("S3.2", 3, "Tokenizer parse errors (information)",
       "share of cases whose error codes match the suite, order ignored", "reported")
def s3_2(ctx: Context) -> Result:
    path = ctx.path("third_party") / "html5lib-tests" / "tokenizer"
    tests = []
    for f in sorted(path.glob("*.test")):
        for t in json.loads(f.read_text(encoding="utf-8")).get("tests", []):
            if "errors" in t and not t.get("doubleEscaped"):
                tests.append(t)
    tests = ctx.scaled(tests, 300)
    outs = ctx.engine().batch(["tokenize-batch", "--json"], [
        {"input": t["input"], "initial_state": t.get("initialStates", ["Data state"])[0],
         "last_start_tag": t.get("lastStartTag")} for t in tests])
    good = sum(1 for t, o in zip(tests, outs) if isinstance(o, dict) and sorted(
        e.get("code", "") for e in o.get("errors", []) if isinstance(e, dict)
    ) == sorted(e["code"] for e in t["errors"]))
    return Result("S3.2", INFO, "reported", f"{pct(good, len(tests)):.1f}% ({good}/{len(tests)})")


def _sample_sources(ctx: Context) -> list[str]:
    try:
        return [page_path(ctx, p).read_text(encoding="utf-8", errors="replace")
                for p in pages(ctx, 10**9)]
    except RefError:
        cases = suites.load_tokenizer_tests(ctx.path("third_party") / "html5lib-tests" /
                                            "tokenizer")
        return [c["input"] for c in cases[::50]] or ["<p>x</p>"]


def _valid_tokens(o) -> bool:
    return isinstance(o, dict) and isinstance(o.get("output"), list) and all(
        isinstance(t, list) and t and t[0] in TOKEN_KINDS for t in o["output"])


@check("S3.3", 3, "Tokenizer robustness",
       "300 mutated documents (seed from the commit) through tokenize-batch", "300 of 300 valid",
       zero_defect=True)
def s3_3(ctx: Context) -> Result:
    rng = gen.rng_for(ctx.seed("S3.3", True))
    srcs = _sample_sources(ctx)
    n = 60 if ctx.quick else 300
    items = [{"input": gen.mutate_html(rng.choice(srcs)[:20000], rng),
              "initial_state": "Data state", "last_start_tag": None} for _ in range(n)]
    outs = ctx.engine().batch(["tokenize-batch", "--json"], items)
    good = sum(_valid_tokens(o) for o in outs)
    return verdict("S3.3", good == n, f"{n} of {n}", f"{good} of {n}", value=float(good))


PATHOLOGICAL = {
    "200k '<'": "<" * 200_000,
    "200k '<!--'": "<!--" * 50_000,
    "200k '&#'": "&#" * 100_000,
    "attribute storm": "<a " + "b=c " * 50_000 + ">",
    "deep nesting": "<div>" * 40_000,
    "long text": "x" * 200_000,
}


@check("S3.4", 3, "Tokenizer on pathological input",
       "6 inputs of ~200 KB (repeated '<', comments, character references, attributes, nesting)",
       "each <= 10 s")
def s3_4(ctx: Context) -> Result:
    slow = []
    for name, text in PATHOLOGICAL.items():
        t0 = time.perf_counter()
        try:
            ctx.engine().batch(["tokenize-batch", "--json"],
                               [{"input": text, "initial_state": "Data state",
                                 "last_start_tag": None}], timeout=10)
        except EngineError as exc:
            if "not implemented" in str(exc):
                raise
            slow.append(f"{name}: {exc}")
            continue
        if time.perf_counter() - t0 > 10:
            slow.append(f"{name}: too slow")
    return verdict("S3.4", not slow, "each <= 10 s", f"{6 - len(slow)} of 6", "\n".join(slow))


@check("S3.5", 3, "Tokenizer speed (information)", "all test pages through tokenize-batch",
       "reported")
def s3_5(ctx: Context) -> Result:
    srcs = _sample_sources(ctx)
    t0 = time.perf_counter()
    ctx.engine().batch(["tokenize-batch", "--json"], [
        {"input": s, "initial_state": "Data state", "last_start_tag": None} for s in srcs])
    secs = time.perf_counter() - t0
    mb = sum(len(s.encode()) for s in srcs) / 1e6
    return Result("S3.5", INFO, "reported", f"{mb:.2f} MB in {secs:.1f} s "
                  f"({mb / secs if secs else 0:.2f} MB/s)")


# =========================================================================== sprint 4


@check("S4.1", 4, "html5lib tree-construction tests (agreed subset)",
       "full documents, scripting off (1592 cases) via tree-batch; html5lib dump compared exactly",
       ">= 99.0% of cases", better="higher")
def s4_1(ctx: Context) -> Result:
    cases = ctx.scaled(suites.agreed_tree_subset(suites.load_tree_tests(
        ctx.path("third_party") / "html5lib-tests" / "tree-construction")), 300)
    outs = ctx.engine().batch(["tree-batch", "--json"],
                              [{"data": c["data"], "scripting": False} for c in cases])
    good, bad = 0, []
    for c, o in zip(cases, outs):
        if isinstance(o, dict) and suites.strip_tree(str(o.get("tree", ""))) == c["expected"]:
            good += 1
        elif len(bad) < 10:
            bad.append(c["name"])
    return _ratio("S4.1", good, len(cases), 99.0, "cases", "\n".join(bad))


@check("S4.2", 4, "Excluded tree cases (information)",
       "fragment and scripting-on cases are outside the agreed subset", "reported")
def s4_2(ctx: Context) -> Result:
    cases = suites.load_tree_tests(ctx.path("third_party") / "html5lib-tests" /
                                   "tree-construction")
    frag = sum(c["fragment"] for c in cases)
    son = sum(c["script_on"] and not c["fragment"] for c in cases)
    return Result("S4.2", INFO, "reported", f"{len(cases)} cases: {frag} fragment, {son} "
                  "scripting-on excluded")


@check("S4.3", 4, "Element ids match Chromium's DOM",
       "engine 'ids PAGE' vs the fixture's element list, every page except js-dom pages",
       "100% of pages", better="higher")
def s4_3(ctx: Context) -> Result:
    good, total, bad = 0, 0, []
    for p in pages(ctx, 5, not_js_dom):
        total += 1
        out, _ = engine_json(ctx, "ids", p)
        want = [e["id"] for e in fixture(ctx, p["id"], MOBILE)["elements"]]
        got = out.get("ids") if isinstance(out, dict) else None
        if got == want:
            good += 1
        else:
            first = next((i for i, (a, b) in enumerate(zip(got or [], want)) if a != b),
                         min(len(got or []), len(want)))
            bad.append(f"{p['id']}: first difference at element {first}")
    return _ratio("S4.3", good, total, 100, "pages", "\n".join(bad[:10]))


@check("S4.4", 4, "Tree builder robustness",
       "300 mutated documents (seed from the commit) via tree-batch: a tree with html, head "
       "and body (or frameset)", "300 of 300", zero_defect=True)
def s4_4(ctx: Context) -> Result:
    rng = gen.rng_for(ctx.seed("S4.4", True))
    srcs = _sample_sources(ctx)
    n = 60 if ctx.quick else 300
    items = [{"data": gen.mutate_html(rng.choice(srcs)[:20000], rng), "scripting": False}
             for _ in range(n)]
    outs = ctx.engine().batch(["tree-batch", "--json"], items)
    good = 0
    for o in outs:
        t = str(o.get("tree", "")) if isinstance(o, dict) else ""
        lines = t.split("\n")
        if "| <html>" in lines and "|   <head>" in lines and (
                "|   <body>" in lines or "|   <frameset>" in lines):
            good += 1
    return verdict("S4.4", good == n, f"{n} of {n}", f"{good} of {n}", value=float(good))


@check("S4.5", 4, "Parse time per page", "wall time of 'ids PAGE' for every page",
       "max <= 10 s", better="lower")
def s4_5(ctx: Context) -> Result:
    times = [engine_json(ctx, "ids", p)[1] for p in pages(ctx, 5)]
    return verdict("S4.5", max(times) <= 10, "max <= 10 s",
                   f"median {statistics.median(times):.2f} s, max {max(times):.2f} s",
                   value=max(times))


# =========================================================================== sprint 5


@check("S5.1", 5, "css-parsing-tests",
       "9 agreed files (277 cases) via css-batch --mode; JSON compared exactly",
       "100% of cases", better="higher")
def s5_1(ctx: Context) -> Result:
    tests = suites.load_css_tests(ctx.path("third_party") / "css-parsing-tests")
    good = total = 0
    bad = []
    for mode, cases in tests.items():
        cases = ctx.scaled(cases, 10)
        outs = ctx.engine().batch(["css-batch", "--mode", mode, "--json"],
                                  [{"input": i} for i, _ in cases])
        for (inp, exp), o in zip(cases, outs):
            total += 1
            if isinstance(o, dict) and "output" in o and suites.css_equal(o["output"], exp):
                good += 1
            elif len(bad) < 10:
                bad.append(f"{mode}: {json.dumps(inp)[:60]}")
    return _ratio("S5.1", good, total, 100, "cases", "\n".join(bad))


def _data(ctx: Context, name: str):
    return json.loads((ctx.path("data") / name).read_text(encoding="utf-8"))


@check("S5.2", 5, "Specificity exact",
       "acceptance/data/specificity.json (hand-written table) via specificity-batch",
       "100% of selectors", better="higher")
def s5_2(ctx: Context) -> Result:
    table = _data(ctx, "specificity.json")
    outs = ctx.engine().batch(["specificity-batch", "--json"],
                              [{"selector": t["selector"]} for t in table])
    bad = [t["selector"] for t, o in zip(table, outs)
           if not isinstance(o, dict) or o.get("specificity") != t["specificity"]]
    return _ratio("S5.2", len(table) - len(bad), len(table), 100, "selectors", "\n".join(bad[:10]))


@check("S5.3", 5, "Selector matching",
       "acceptance/data/selectors.json against acceptance/data/selectors.html via select-batch",
       "100% of selectors", better="higher")
def s5_3(ctx: Context) -> Result:
    table = _data(ctx, "selectors.json")
    page = str(ctx.path("data") / "selectors.html")
    outs = ctx.engine().batch(["select-batch", page, *fonts_args(ctx), "--json"],
                              [{"selector": t["selector"]} for t in table])
    bad = [t["selector"] for t, o in zip(table, outs)
           if not isinstance(o, dict) or o.get("ids") != t["ids"]]
    return _ratio("S5.3", len(table) - len(bad), len(table), 100, "selectors", "\n".join(bad[:10]))


def _stylesheets(ctx: Context) -> list[str]:
    from acceptance.helpers import page_resources

    out = []
    for p in pages(ctx, 5):
        text = page_path(ctx, p).read_text(encoding="utf-8", errors="replace")
        out += re.findall(r"<style\b[^>]*>(.*?)</style>", text, re.I | re.S)
        out += [r.read_text(encoding="utf-8", errors="replace") for r in page_resources(ctx, p)]
    return out


@check("S5.4", 5, "Every test-page stylesheet parses",
       "<style> contents and linked .css files of every page via css-batch --mode stylesheet",
       "100% of stylesheets", better="higher")
def s5_4(ctx: Context) -> Result:
    sheets = _stylesheets(ctx)
    outs = ctx.engine().batch(["css-batch", "--mode", "stylesheet", "--json"],
                              [{"input": s} for s in sheets])
    good = sum(isinstance(o, dict) and isinstance(o.get("output"), list) for o in outs)
    return _ratio("S5.4", good, len(sheets), 100, "stylesheets")


@check("S5.5", 5, "CSS parser robustness",
       "300 mutated stylesheets (seed from the commit) via css-batch --mode stylesheet",
       "300 of 300", zero_defect=True)
def s5_5(ctx: Context) -> Result:
    rng = gen.rng_for(ctx.seed("S5.5", True))
    try:
        base = _stylesheets(ctx) or ["a{b:c}"]
    except RefError:
        base = [i for i, _ in suites.load_css_tests(ctx.path("third_party") /
                                                    "css-parsing-tests")["stylesheet"]]
    n = 60 if ctx.quick else 300
    outs = ctx.engine().batch(["css-batch", "--mode", "stylesheet", "--json"],
                              [{"input": gen.mutate_css(rng.choice(base)[:20000], rng)}
                               for _ in range(n)])
    good = sum(isinstance(o, dict) and isinstance(o.get("output"), list) for o in outs)
    return verdict("S5.5", good == n, f"{n} of {n}", f"{good} of {n}", value=float(good))


# =========================================================================== sprint 6


def norm_value(prop: str, value: str) -> str:
    v = re.sub(r"\s+", " ", str(value).strip().lower())
    if prop == "font-family":
        v = ",".join(part.strip().strip("\"'") for part in v.split(","))
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)px", v)
    if m:
        return f"{round(float(m.group(1)), 2):g}px"
    return v


@check("S6.1", 6, "Computed styles agree with Chromium",
       "'style PAGE --bucket' vs fixture styles for 34 cascade properties, rendered elements, "
       "every page except js-dom", ">= 99.0% of values in every bucket", better="higher")
def s6_1(ctx: Context) -> Result:
    per = {b: [0, 0] for b in BUCKETS}
    worst = []
    for p in pages(ctx, 4, not_js_dom):
        for b in BUCKETS:
            out, _ = engine_json(ctx, "style", p, b)
            eng = {e.get("id"): e.get("style", {}) for e in out.get("elements", [])}
            for el in counted_elements(fixture(ctx, p["id"], b)):
                got = eng.get(el["id"], {})
                for prop in CASCADE_PROPS:
                    per[b][1] += 1
                    if norm_value(prop, got.get(prop, "")) == norm_value(prop, el["style"][prop]):
                        per[b][0] += 1
                    elif len(worst) < 12:
                        worst.append(f"{p['id']} {b} {el['id']} {prop}: "
                                     f"{got.get(prop)!r} vs {el['style'][prop]!r}")
    low = min(pct(a, t) for a, t in per.values())
    return verdict("S6.1", low >= 99.0, ">= 99.0% in every bucket",
                   "; ".join(f"{b}: {pct(a, t):.2f}%" for b, (a, t) in per.items()),
                   "\n".join(worst), low)


@check("S6.2", 6, "Media queries per bucket",
       "acceptance/data/media.json (hand-written) via media-batch", "100% of queries",
       better="higher")
def s6_2(ctx: Context) -> Result:
    table = _data(ctx, "media.json")
    outs = ctx.engine().batch(["media-batch", "--json"], [{"query": t["query"]} for t in table])
    bad = [t["query"] for t, o in zip(table, outs) if o != t["expected"]]
    return _ratio("S6.2", len(table) - len(bad), len(table), 100, "queries", "\n".join(bad[:10]))


@check("S6.3", 6, "Styles for every element",
       "the style output lists every fixture element, every page except js-dom, every bucket",
       "100% of page x bucket", better="higher")
def s6_3(ctx: Context) -> Result:
    good = total = 0
    bad = []
    for p in pages(ctx, 4, not_js_dom):
        for b in BUCKETS:
            total += 1
            out, _ = engine_json(ctx, "style", p, b)
            ids = {e.get("id") for e in out.get("elements", [])}
            missing = [e["id"] for e in fixture(ctx, p["id"], b)["elements"] if e["id"] not in ids]
            if missing:
                bad.append(f"{p['id']} {b}: {len(missing)} missing, e.g. {missing[0]}")
            else:
                good += 1
    return _ratio("S6.3", good, total, 100, "page x bucket", "\n".join(bad[:10]))


def testpages_copy(ctx: Context) -> Path:
    """A temporary copy of testpages/ (mutated pages go there, so relative CSS still resolves)."""
    if "testpages_copy" not in ctx.cache:
        tmp = tempfile.TemporaryDirectory()
        shutil.copytree(ctx.path("testpages"), Path(tmp.name) / "testpages")
        ctx.cache["testpages_copy"] = tmp
    return Path(ctx.cache["testpages_copy"].name) / "testpages"


def run_mutated(ctx: Context, check_id: str, command: str, n: int, validate) -> Result:
    """Write mutated copies into a temporary copy of testpages/ and run the engine on them."""
    rng = gen.rng_for(ctx.seed(check_id, True))
    src = pages(ctx, 10**9)
    good, bad = 0, []
    for i in range(n):
        p = rng.choice(src)
        orig = page_path(ctx, p)
        target = (testpages_copy(ctx) / p["file"]).parent / f"acceptance-mut-{i}.html"
        target.write_text(gen.mutate_html(orig.read_text(encoding="utf-8", errors="replace"),
                                          rng), encoding="utf-8")
        try:
            args = [command, str(target), *fonts_args(ctx), "--bucket", MOBILE, "--json"]
            out = ctx.engine().json(args)
            problem = validate(out)
        except EngineUnsupported:
            problem = None
        except EngineError as exc:
            if "not implemented" in str(exc):
                raise
            problem = str(exc)
        finally:
            target.unlink(missing_ok=True)
        if problem:
            bad.append(f"mutation {i} of {p['id']}: {problem}")
        else:
            good += 1
    return verdict(check_id, good == n, f"{n} of {n}", f"{good} of {n}", "\n".join(bad[:10]),
                   float(good))


@check("S6.4", 6, "Style robustness",
       "30 mutated test pages (seed from the commit) through 'style'", "30 of 30 (exit 0 or 3)",
       zero_defect=True)
def s6_4(ctx: Context) -> Result:
    return run_mutated(ctx, "S6.4", "style", 6 if ctx.quick else 30,
                       lambda o: None if isinstance(o, dict) and isinstance(
                           o.get("elements"), list) else "malformed output")


@check("S6.5", 6, "Style time (information)", "wall time of 'style' per page and bucket",
       "reported")
def s6_5(ctx: Context) -> Result:
    times = [engine_json(ctx, "style", p, b)[1] for p in pages(ctx, 4, not_js_dom)
             for b in BUCKETS]
    return Result("S6.5", INFO, "reported",
                  f"median {statistics.median(times):.2f} s, max {max(times):.2f} s")


# =========================================================================== sprint 7


def _font(ctx: Context, path: Path):
    key = ("font", str(path))
    if key not in ctx.cache:
        ctx.cache[key] = read_font(path.read_bytes())
    return ctx.cache[key]


def _font_batch(ctx: Context, path: Path, texts: list[str], sizes: list[float]):
    return ctx.engine().batch(["font-batch", str(path), "--json"],
                              [{"text": t, "size": s} for t, s in zip(texts, sizes)])


def _check_measure(t, text: str, size: float, o) -> str | None:
    if not isinstance(o, dict):
        return "malformed"
    gids = [t.glyph(ord(c)) for c in text]
    if o.get("glyphs") != gids:
        return "glyph ids"
    if o.get("advances") != [t.advance(g) for g in gids]:
        return "advances"
    if o.get("kerning") != [t.kern.get((a, b), 0) for a, b in zip(gids, gids[1:])]:
        return "kerning"
    w = t.width_px(text, size)
    if not isinstance(o.get("width"), (int, float)) or abs(o["width"] - w) > 1e-6 + 1e-9 * abs(w):
        return f"width {o.get('width')} vs {w}"
    return None


@check("S7.1", 7, "Glyph mapping exact",
       "every cmap code point (plus unmapped ones) via font-batch vs the runner's own reader",
       "100% of strings", better="higher")
def s7_1(ctx: Context) -> Result:
    good = total = 0
    bad = []
    for f in font_files(ctx):
        t = _font(ctx, f)
        cps = [c for c in sorted(t.cmap) if not 0xD800 <= c <= 0xDFFF]
        cps = ctx.scaled(cps, max(1, len(cps) // 10)) + [0xE0FF, 0x10FFFD, 0x2FFFF]
        texts = ["".join(chr(c) for c in cps[i:i + 40]) for i in range(0, len(cps), 40)]
        outs = _font_batch(ctx, f, texts, [16.0] * len(texts))
        for text, o in zip(texts, outs):
            total += 1
            why = _check_measure(t, text, 16.0, o)
            if why is None:
                good += 1
            elif len(bad) < 10:
                bad.append(f"{f.name}: {why}")
    return _ratio("S7.1", good, total, 100, "strings", "\n".join(bad))


@check("S7.2", 7, "Advance widths exact",
       "font-info advances for every glyph vs the runner's hmtx reading", "100% of glyphs",
       better="higher")
def s7_2(ctx: Context) -> Result:
    good = total = 0
    for f in font_files(ctx):
        t = _font(ctx, f)
        info = ctx.engine().json(["font-info", str(f), "--json"])
        got = info.get("advances", []) if isinstance(info, dict) else []
        total += t.num_glyphs
        good += sum(1 for i in range(t.num_glyphs) if i < len(got) and got[i] == t.advances[i])
    return _ratio("S7.2", good, total, 100, "glyphs")


@check("S7.3", 7, "Kerning pairs exact", "font-kern vs the runner's kern-table reading",
       "identical sets")
def s7_3(ctx: Context) -> Result:
    notes, ok_all = [], True
    for f in font_files(ctx):
        t = _font(ctx, f)
        out = ctx.engine().json(["font-kern", str(f), "--json"])
        got = {(a, b): v for a, b, v in out.get("pairs", [])} if isinstance(out, dict) else None
        same = got == t.kern
        ok_all &= same
        notes.append(f"{f.name}: {len(t.kern)} pairs ({t.kern_note}), engine "
                     f"{len(got) if got is not None else 'malformed'}{'' if same else ' DIFFER'}")
    return verdict("S7.3", ok_all, "identical", "identical" if ok_all else "different",
                   "\n".join(notes))


@check("S7.4", 7, "Text widths exact",
       "1000 random strings and sizes (seed from the commit) via font-batch",
       "1000 of 1000 within 1e-6 px", zero_defect=True)
def s7_4(ctx: Context) -> Result:
    rng = gen.rng_for(ctx.seed("S7.4", True))
    n = 200 if ctx.quick else 1000
    good, bad = 0, []
    files = font_files(ctx)
    per = n // len(files) + 1
    total = 0
    for f in files:
        t = _font(ctx, f)
        texts = [gen.random_text(rng, rng.randrange(1, 80)) for _ in range(per)]
        sizes = [round(rng.uniform(6, 96), 2) for _ in range(per)]
        for text, size, o in zip(texts, sizes, _font_batch(ctx, f, texts, sizes)):
            total += 1
            why = _check_measure(t, text, size, o)
            if why is None:
                good += 1
            elif len(bad) < 10:
                bad.append(f"{f.name} {text[:20]!r}: {why}")
    return verdict("S7.4", good == total, f"{total} of {total}", f"{good} of {total}",
                   "\n".join(bad), float(good))


@check("S7.5", 7, "Font metrics exact",
       "font-info: units per em, glyph count, hhea and OS/2 vertical metrics, table list",
       "identical")
def s7_5(ctx: Context) -> Result:
    bad = []
    for f in font_files(ctx):
        t = _font(ctx, f)
        info = ctx.engine().json(["font-info", str(f), "--json"])
        want = {"units_per_em": t.units_per_em, "num_glyphs": t.num_glyphs,
                "hhea": {k: t.hhea[k] for k in ("ascender", "descender", "line_gap")},
                "os2": t.os2, "tables": t.tables}
        for k, v in want.items():
            if not isinstance(info, dict) or info.get(k) != v:
                bad.append(f"{f.name} {k}: {info.get(k) if isinstance(info, dict) else '?'} "
                           f"vs {v}")
    return verdict("S7.5", not bad, "identical", f"{len(bad)} differences", "\n".join(bad))


@check("S7.6", 7, "Font reader robustness",
       "100 corrupted copies of the font (seed from the commit) through font-info",
       "100 of 100: exit 0 or 3 within 10 s", zero_defect=True)
def s7_6(ctx: Context) -> Result:
    rng = gen.rng_for(ctx.seed("S7.6", True))
    data = font_files(ctx)[0].read_bytes()
    n = 20 if ctx.quick else 100
    good, bad = 0, []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(n):
            path = Path(tmp) / f"m{i}.ttf"
            path.write_bytes(gen.mutate_bytes(data, rng))
            try:
                ctx.engine().json(["font-info", str(path), "--json"], timeout=10)
                good += 1
            except EngineUnsupported:
                good += 1
            except EngineError as exc:
                if "not implemented" in str(exc):
                    raise
                bad.append(f"mutation {i}: {exc}")
    return verdict("S7.6", good == n, f"{n} of {n}", f"{good} of {n}", "\n".join(bad[:10]),
                   float(good))


@check("S7.7", 7, "Font measuring speed (information)", "1000 strings via font-batch",
       "reported")
def s7_7(ctx: Context) -> Result:
    rng = random.Random(7)
    texts = [gen.random_text(rng, 40) for _ in range(1000)]
    t0 = time.perf_counter()
    _font_batch(ctx, font_files(ctx)[0], texts, [16.0] * 1000)
    return Result("S7.7", INFO, "reported", f"{time.perf_counter() - t0:.2f} s for 1000 strings")


# =========================================================================== sprint 8


@check("S8.1", 8, "Unicode line-break tests",
       "third_party/unicode-15.0.0/LineBreakTest.txt (7654 cases) via linebreak-batch",
       "100% of cases", better="higher")
def s8_1(ctx: Context) -> Result:
    cases = ctx.scaled(suites.load_linebreak_tests(
        ctx.path("third_party") / "unicode-15.0.0" / "LineBreakTest.txt"), 800)
    outs = ctx.engine().batch(["linebreak-batch", "--json"], [{"text": t} for t, _ in cases])
    bad = [f"{t!r}" for (t, br), o in zip(cases, outs)
           if not isinstance(o, dict) or o.get("breaks") != br]
    return _ratio("S8.1", len(cases) - len(bad), len(cases), 100, "cases", "\n".join(bad[:10]))


@check("S8.2", 8, "Break structure on random text",
       "500 random texts (seed from the commit): breaks increasing, inside the text, ending at "
       "its length, containing every mandatory break (BK, CR, LF, NL)", "500 of 500",
       zero_defect=True)
def s8_2(ctx: Context) -> Result:
    rng = gen.rng_for(ctx.seed("S8.2", True))
    ranges = suites.load_linebreak_classes(ctx.path("third_party") / "unicode-15.0.0" /
                                           "LineBreak.txt")
    n = 100 if ctx.quick else 500
    texts = [gen.random_text(rng, rng.randrange(1, 120)) for _ in range(n)]
    outs = ctx.engine().batch(["linebreak-batch", "--json"], [{"text": t} for t in texts])
    good, bad = 0, []
    for t, o in zip(texts, outs):
        br = o.get("breaks") if isinstance(o, dict) else None
        okay = (isinstance(br, list) and br and all(isinstance(x, int) for x in br)
                and br == sorted(set(br)) and br[0] >= 1 and br[-1] == len(t)
                and set(suites.mandatory_breaks(t, ranges)) <= set(br))
        if okay:
            good += 1
        elif len(bad) < 10:
            bad.append(repr(t[:40]))
    return verdict("S8.2", good == n, f"{n} of {n}", f"{good} of {n}", "\n".join(bad),
                   float(good))


def _golden_lines(ctx: Context):
    for name, obj in golden(ctx).items():
        page = golden_page(ctx, name)
        for b in BUCKETS:
            out, _ = engine_json(ctx, "lines", page, b)
            eng = {e.get("id"): e.get("lines", []) for e in out.get("elements", [])}
            yield name, b, obj["buckets"][b]["elements"], eng


@check("S8.3", 8, "Line counts on golden pages",
       "'lines PAGE --bucket' count vs the hand-computed 'lines' of every golden element",
       "100% of elements", better="higher")
def s8_3(ctx: Context) -> Result:
    good = total = 0
    bad = []
    for name, b, expected, eng in _golden_lines(ctx):
        for el in expected:
            if "lines" not in el:
                continue
            total += 1
            got = len(eng.get(el["id"], []))
            if got == el["lines"]:
                good += 1
            elif len(bad) < 10:
                bad.append(f"{name} {b} {el['id']}: {got} lines vs {el['lines']}")
    return _ratio("S8.3", good, total, 100, "elements", "\n".join(bad))


@check("S8.4", 8, "Run widths on golden pages",
       "every text run's width vs the runner's own font measurement", "100% within 0.01 px",
       better="higher")
def s8_4(ctx: Context) -> Result:
    good = total = 0
    bad = []
    fonts_dir = ctx.path("fonts")
    for name, b, _, eng in _golden_lines(ctx):
        for eid, lines in eng.items():
            for line in lines:
                for run in line.get("runs", []):
                    total += 1
                    try:
                        t = _font(ctx, fonts_dir / Path(str(run.get("font"))).name)
                        w = t.width_px(str(run.get("text", "")), float(run.get("size", 0)))
                    except (OSError, FontReadError, ValueError):
                        w = None
                    if w is not None and abs(float(run.get("width", -1)) - w) <= 0.01:
                        good += 1
                    elif len(bad) < 10:
                        bad.append(f"{name} {b} {eid} {run.get('text', '')[:20]!r}: "
                                   f"{run.get('width')} vs {w}")
    return _ratio("S8.4", good, total, 100, "runs", "\n".join(bad))


@check("S8.5", 8, "Line-break speed (information)", "all LineBreakTest cases in one batch",
       "reported")
def s8_5(ctx: Context) -> Result:
    cases = suites.load_linebreak_tests(ctx.path("third_party") / "unicode-15.0.0" /
                                        "LineBreakTest.txt")
    t0 = time.perf_counter()
    ctx.engine().batch(["linebreak-batch", "--json"], [{"text": t} for t, _ in cases])
    return Result("S8.5", INFO, "reported", f"{time.perf_counter() - t0:.2f} s for "
                  f"{len(cases)} texts")


manual("M8.1", 8, "Wrapping looks right",
       "scripts/try_text.sh 'some long sentence' 200 prints lines; they break where you expect",
       "plausible")

