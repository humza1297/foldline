"""Self-tests of the acceptance runner. PROTECTED FILE.

They prove that each kind of check passes a correct stand-in engine (or harness) and fails a
deliberately broken one, on small synthetic references, and that the runner's own metric code,
reference loaders and every-sprint checks behave as docs/interfaces.md says. None of them uses
the real engine, so they all pass on the empty scaffold.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from acceptance import accept, checks_common, metrics, suites
from acceptance.core import (
    FAIL,
    PASS,
    REGISTRY,
    Context,
    Result,
    apply_decisions,
    read_decisions,
)
from acceptance.fontread import read_font
from acceptance.helpers import oracle_plan
from acceptance.refs import STYLE_PROPS, fixture_errors, plan_errors
from acceptance.synthfont import build_font

ROOT = Path(__file__).resolve().parent.parent
RUNNER = ROOT / "acceptance"
BUCKETS = {"360x800": (360, 800), "768x1024": (768, 1024), "1440x900": (1440, 900)}
PAGE_HTML = (
    "<!DOCTYPE html><html><head><title>t</title></head><body style='margin:0'>"
    "<div style='height:500px'>a</div><div style='height:600px'><p>b</p></div>"
    "<div style='height:400px'>c</div></body></html>\n"
)


# --------------------------------------------------------------------------- synthetic data


def make_fixture(page_id: str, bucket: str, sha: str) -> dict:
    w, h = BUCKETS[bucket]
    style = {p: "0px" for p in STYLE_PROPS}

    def el(eid, tag, box):
        out = {"id": eid, "tag": tag, "box": box}
        if box is not None:
            out["style"] = style
        return out

    return {
        "format": 1, "page": page_id, "page_sha256": sha, "bucket": bucket,
        "viewport": {"width": w, "height": h}, "device_scale_factor": 1,
        "chromium_version": "0.0-test", "playwright_version": "0.0-test",
        "captured_at": "2026-01-01T00:00:00Z",
        "font_config": {"mode": "fonts-dir-only", "fonts": []},
        "document": {"scroll_width": w, "scroll_height": 1500},
        "elements": [
            el("html", "html", {"x": 0, "y": 0, "width": w, "height": 1500}),
            el("html/head[0]", "head", None),
            el("html/head[0]/title[0]", "title", None),
            el("html/body[1]", "body", {"x": 0, "y": 0, "width": w, "height": 1500}),
            el("html/body[1]/div[0]", "div", {"x": 0, "y": 0, "width": w, "height": 500}),
            el("html/body[1]/div[1]", "div", {"x": 0, "y": 500, "width": w, "height": 600}),
            el("html/body[1]/div[1]/p[0]", "p", {"x": 0, "y": 516, "width": w, "height": 20}),
            el("html/body[1]/div[2]", "div", {"x": 0, "y": 1100, "width": w, "height": 400}),
        ],
        "layout_shift_entries": [], "lcp_entries": [],
    }


@pytest.fixture
def site(tmp_path: Path) -> Path:
    """A tiny checkout: one test page, its fixtures, a synthetic font and a tokenizer suite."""
    tp = tmp_path / "testpages" / "own"
    tp.mkdir(parents=True)
    (tp / "p.html").write_text(PAGE_HTML, encoding="utf-8", newline="\n")
    sha = hashlib.sha256((tp / "p.html").read_bytes()).hexdigest()
    manifest = {"format": 1, "pages": [{"id": "own/p", "file": "own/p.html", "source": "own",
                                        "license": "own", "origin": "", "categories": ["block"],
                                        "js_sized": [], "notes": "synthetic"}]}
    (tmp_path / "testpages" / "manifest.json").write_text(json.dumps(manifest), "utf-8")
    for b in BUCKETS:
        d = tmp_path / "fixtures" / "own" / "p"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{b}.json").write_text(json.dumps(make_fixture("own/p", b, sha)), "utf-8")
    fonts = tmp_path / "fonts"
    fonts.mkdir()
    mapping = {ord(c): i + 1 for i, c in enumerate(" AVWabc")}
    advances = [500, 250, 667, 667, 944, 556, 556, 500]
    kern = {(2, 3): -74, (3, 2): -74, (2, 4): -40}
    (fonts / "Synth.ttf").write_bytes(build_font(mapping, advances, kern, cmap_format=12))
    tok = tmp_path / "third_party" / "html5lib-tests" / "tokenizer"
    tok.mkdir(parents=True)
    (tok / "mini.test").write_text(json.dumps({"tests": [
        {"description": "start tag", "input": "<p>", "output": [["StartTag", "p", {}]]},
        {"description": "text", "input": "ab", "output": [["Character", "ab"]],
         "initialStates": ["Data state", "RCDATA state"]},
    ]}), "utf-8")
    return tmp_path


def ctx_for(root: Path, monkeypatch, mode: str = "good", engine: bool = True) -> Context:
    monkeypatch.setenv("FOLDLINE_STANDIN_MODE", mode)
    monkeypatch.setenv("FOLDLINE_STANDIN_DATA", str(RUNNER / "data"))
    monkeypatch.setenv("FOLDLINE_STANDIN_ROOT", str(root))
    ctx = Context(root=root, sprint=19, commit_override="0" * 40)
    ctx.paths["data"] = RUNNER / "data"
    ctx.paths["src"] = ROOT / "src"
    if engine:
        ctx.engine_cmd = [sys.executable, str(RUNNER / "standin_engine.py")]
    ctx.harness_cmd["compare"] = [sys.executable, str(RUNNER / "standin_harness.py")]
    return ctx


def run(check_id: str, ctx: Context) -> Result:
    results = accept.run_spec(REGISTRY[check_id], ctx)
    assert len(results) == 1
    return results[0]


def tokenizer_answers(root: Path, monkeypatch) -> None:
    cases = suites.load_tokenizer_tests(root / "third_party" / "html5lib-tests" / "tokenizer")
    answers = {"tokenize-batch": {}}
    for c in cases:
        item = {"input": c["input"], "initial_state": c["initial_state"],
                "last_start_tag": c["last_start_tag"]}
        answers["tokenize-batch"][json.dumps(item, sort_keys=True)] = {"output": c["expected"]}
    path = root / "answers.json"
    path.write_text(json.dumps(answers), "utf-8")
    monkeypatch.setenv("FOLDLINE_STANDIN_ANSWERS", str(path))


# --------------------------------------------------------------------------- engine checks

ENGINE_CHECKS = ["S3.1", "S5.2", "S5.3", "S6.2", "S7.1", "S7.2", "S7.3", "S7.4", "S7.5",
                 "S13.1", "S13.2", "S13.6"]
BROKEN_FAILS = ["S3.1", "S5.2", "S5.3", "S6.2", "S7.1", "S7.2", "S7.3", "S7.4", "S13.1",
                "S13.2"]


@pytest.mark.parametrize("check_id", ENGINE_CHECKS + ["S13.3", "S13.4"])
def test_correct_engine_passes(site, monkeypatch, check_id):
    tokenizer_answers(site, monkeypatch)
    r = run(check_id, ctx_for(site, monkeypatch, "good"))
    assert r.status == PASS, r.lines()


@pytest.mark.parametrize("check_id", BROKEN_FAILS)
def test_broken_engine_fails(site, monkeypatch, check_id):
    tokenizer_answers(site, monkeypatch)
    r = run(check_id, ctx_for(site, monkeypatch, "broken"))
    assert r.status == FAIL, r.lines()


@pytest.mark.parametrize("mode,measured", [("crash", "engine error"),
                                           ("not-implemented", "not implemented"),
                                           ("garbage", "engine error")])
def test_engine_failures_are_fail(site, monkeypatch, mode, measured):
    for check_id in ("S7.5", "S5.2", "S13.1"):
        r = run(check_id, ctx_for(site, monkeypatch, mode))
        assert r.status == FAIL and r.measured == measured, r.lines()


def test_missing_reference_is_fail(site, monkeypatch):
    shutil.rmtree(site / "fonts")
    (site / "fonts").mkdir()
    r = run("S7.2", ctx_for(site, monkeypatch))
    assert r.status == FAIL and r.measured == "reference missing"


def test_real_scaffold_engine_is_not_implemented(site, monkeypatch):
    r = run("S13.1", ctx_for(site, monkeypatch, engine=False))
    assert r.status == FAIL and r.measured == "not implemented"


# --------------------------------------------------------------------------- harness checks


@pytest.mark.parametrize("check_id", ["S1.4", "S1.5"])
def test_harness_agreement(site, monkeypatch, check_id):
    assert run(check_id, ctx_for(site, monkeypatch, "good")).status == PASS
    assert run(check_id, ctx_for(site, monkeypatch, "broken")).status == FAIL


def test_harness_not_implemented_is_fail(site, monkeypatch):
    ctx = ctx_for(site, monkeypatch)
    ctx.harness_cmd.clear()
    ctx.root = ROOT  # the scaffold's own harness stubs exit 4
    ctx.paths.update(fixtures=site / "fixtures", testpages=site / "testpages")
    r = run("S1.4", ctx)
    assert r.status == FAIL and "not implemented" in r.detail


# --------------------------------------------------------------------------- metrics


def test_median_and_p95():
    assert metrics.median([]) == 0.0
    assert metrics.median([3, 1, 2, 10]) == 2.5
    values = list(range(1, 101))
    assert metrics.p95(values) == 95
    assert metrics.p95([7]) == 7


def test_above_fold_rule():
    assert metrics.above_fold({"x": 0, "y": 799.9, "width": 1, "height": 1}, 800)
    assert not metrics.above_fold({"x": 0, "y": 800, "width": 1, "height": 1}, 800)
    assert not metrics.above_fold({"x": 0, "y": 0, "width": 1, "height": 0}, 800)
    assert not metrics.above_fold(None, 800)


def test_union_area():
    assert metrics.union_area([(0, 0, 10, 10), (5, 5, 15, 15)]) == 175
    assert metrics.union_area([(0, 0, 10, 10), (0, 0, 10, 10)]) == 100
    assert metrics.union_area([]) == 0


def test_calculated_cls_hand_example():
    fx = make_fixture("own/p", "360x800", "0" * 64)
    plan = oracle_plan(fx)
    assert metrics.calculated_cls(fx, plan) == 0.0
    # Defer div[1] (600 px) with a 550 px placeholder: div[2] moves by 50 px. The viewport top
    # is 500, so div[2]'s rectangles before (1050-1450) and after (1100-1500) clip to 1050-1300:
    # impact = 360 x 250 / (360 x 800) = 0.3125; distance = 50 / 800; CLS = 0.01953125.
    for e in plan["elements"]:
        if e["id"] == "html/body[1]/div[1]":
            e.update(decision="defer", placeholder={"fragment": "fx", "height": 550.0})
        if e["id"] == "html/body[1]/div[1]/p[0]":
            e.update(decision="defer", placeholder=None)
    assert plan_errors(plan, "360x800") == []
    assert abs(metrics.calculated_cls(fx, plan) - 0.01953125) < 1e-12


def test_fold_stats_and_false_deferrals():
    fx = make_fixture("own/p", "360x800", "0" * 64)
    s = metrics.fold_stats(fx, oracle_plan(fx))
    assert (s["agree"], s["total"], s["false_deferrals"]) == (5, 5, [])
    s = metrics.fold_stats(fx, oracle_plan(fx, ("html/body[1]/div[0]",)))
    assert s["false_deferrals"] == ["html/body[1]/div[0]"]
    empty = {"elements": []}
    assert len(metrics.fold_stats(fx, empty)["false_deferrals"]) == 4  # missing = deferred


def test_reassembly():
    src = b"<html><head></head><body><div>keep</div><div>later</div></body></html>"
    first = (b'<html><head><style data-foldline-style>[data-foldline="f0"]{height:20px!important;'
             b'}</style></head><body><div>keep</div><div data-foldline="f0"></div>'
             b'<script data-foldline-loader data-base="/x/" src="/f.js" defer></script>'
             b"</body></html>")
    rebuilt, ranges, errors = metrics.reassemble(first, {"f0": b"later"})
    assert rebuilt == src and errors == []
    assert src[ranges[0][0]:ranges[0][1]] == b"later"
    assert metrics.placeholder_heights_in_style(first) == {"f0": 20.0}
    _, _, errors = metrics.reassemble(first, {})
    assert errors
    assert metrics.start_tag_at(src, 25, "div") and not metrics.start_tag_at(src, 26, "div")


# --------------------------------------------------------------------------- references


def test_fixture_validator_catches_planted_errors():
    fx = make_fixture("own/p", "360x800", "0" * 64)
    assert fixture_errors(fx, "own/p", "360x800") == []
    bad = json.loads(json.dumps(fx))
    bad["elements"][4]["box"]["width"] = -1
    assert any(e == "html/body[1]/div[0]" for e, _ in fixture_errors(bad))
    bad = json.loads(json.dumps(fx))
    bad["elements"].insert(5, json.loads(json.dumps(bad["elements"][4])))
    assert fixture_errors(bad)
    bad = json.loads(json.dumps(fx))
    del bad["elements"][5]["box"]["height"]
    assert fixture_errors(bad)


def test_packed_suites_load_with_known_counts():
    tp = ROOT / "third_party"
    tok = suites.load_tokenizer_tests(tp / "html5lib-tests" / "tokenizer")
    tree = suites.agreed_tree_subset(suites.load_tree_tests(
        tp / "html5lib-tests" / "tree-construction"))
    css = suites.load_css_tests(tp / "css-parsing-tests")
    lb = suites.load_linebreak_tests(tp / "unicode-15.0.0" / "LineBreakTest.txt")
    assert (len(tok), len(tree), sum(len(v) for v in css.values()), len(lb)) == (
        7032, 1592, 277, 7654)


def test_reference_tables_are_well_formed():
    data = RUNNER / "data"
    spec = json.loads((data / "specificity.json").read_text("utf-8"))
    sel = json.loads((data / "selectors.json").read_text("utf-8"))
    media = json.loads((data / "media.json").read_text("utf-8"))
    assert all(len(r["specificity"]) == 3 for r in spec)
    assert all(isinstance(r["ids"], list) for r in sel)
    assert all(set(r["expected"]) == set(BUCKETS) for r in media)
    assert len({r["selector"] for r in sel}) == len(sel)


def test_font_reader_round_trip():
    data = build_font({0x41: 1, 0x56: 2}, [500, 600, 700], {(1, 2): -50})
    t = read_font(data)
    assert (t.units_per_em, t.num_glyphs, t.advances) == (1000, 3, [500, 600, 700])
    assert t.width_px("AV", 10) == (600 + 700 - 50) * 10 / 1000
    assert t.glyph(0x42) == 0


# --------------------------------------------------------------------------- every-sprint checks


def test_import_scan_c3(tmp_path):
    pkg = tmp_path / "foldline"
    (pkg / "adapters" / "django").mkdir(parents=True)
    (pkg / "__init__.py").write_text("import json\n", "utf-8")
    assert checks_common.import_scan(tmp_path) == []
    (pkg / "bad.py").write_text("import html5lib\nfrom django import http\n", "utf-8")
    (pkg / "adapters" / "django" / "ok.py").write_text("from django import http\n", "utf-8")
    problems = checks_common.import_scan(tmp_path)
    assert len(problems) == 2 and all("bad.py" in p for p in problems)


def test_core_import_c4(tmp_path):
    ctx = Context(root=ROOT, sprint=1)
    r = run("C4", ctx)
    assert r.status == PASS, r.lines()
    pkg = tmp_path / "foldline"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", "utf-8")
    (pkg / "bad.py").write_text("import no_such_module_xyz\n", "utf-8")
    ctx.paths["src"] = tmp_path
    r = run("C4", ctx)
    assert r.status == FAIL and "no_such_module_xyz" in r.detail


def test_js_size_c5(tmp_path, monkeypatch):
    js = tmp_path / "foldline" / "static"
    js.mkdir(parents=True)
    ctx = Context(root=tmp_path, sprint=1)
    ctx.paths["src"] = tmp_path
    (js / "foldline.js").write_bytes(b"x" * 2047)
    assert run("C5", ctx).status == PASS
    (js / "foldline.js").write_bytes(b"x" * 2048)
    assert run("C5", ctx).status == FAIL


def test_skip_rules_c8_c9():
    cases = [{"nodeid": "tests/a.py::t", "outcome": "skipped", "message": "sprint 4: tree"},
             {"nodeid": "tests/a.py::u", "outcome": "skipped", "message": "flaky"},
             {"nodeid": "tests/a.py::v", "outcome": "passed", "message": ""}]
    assert len(checks_common.skip_violations(cases, 3)) == 1  # 'flaky' names no sprint
    assert len(checks_common.skip_violations(cases, 4)) == 2
    assert len(checks_common.skip_violations(cases, 7)) == 1  # sprint 4 runs in parallel to 7
    assert len(checks_common.skip_violations(cases, 9)) == 2  # sprint 9 needs sprint 4
    required = [(4, "tests/a.py::t"), (0, "tests/a.py::v"), (9, "tests/a.py::gone")]
    assert len(checks_common.required_violations(cases, required, 3)) == 1  # gone
    assert len(checks_common.required_violations(cases, required, 4)) == 2  # + still skipped
    assert len(checks_common.required_violations(cases, required, 7)) == 1  # 4 not needed


def test_sprint_dependency_table():
    from acceptance.sprintdeps import DEPENDS, can_run_alongside, prerequisites
    assert prerequisites(0) == set()
    assert prerequisites(6) == {0, 3, 4, 5}
    assert prerequisites(9) == {0, 1, 2, 3, 4, 5, 6, 7}  # the three tracks join
    assert prerequisites(19) == set(range(19))
    for track in ((1, 2), (3, 4, 5, 6), (7,)):  # the tracks are independent of each other
        for other in ((1, 2), (3, 4, 5, 6), (7,)):
            if track != other:
                assert all(k in can_run_alongside(j) for j in track for k in other)
    assert 12 in can_run_alongside(10) and 15 in can_run_alongside(14)
    assert 17 in can_run_alongside(16)
    for k, deps in DEPENDS.items():  # every sprint page states its prerequisites
        page = (ROOT / "docs" / "sprints" / f"sprint-{k:02d}.md").read_text("utf-8")
        line = next(x for x in page.splitlines() if "Accepted before starting" in x)
        named = {int(x) for x in __import__("re").findall(r"`sprint-(\d+)`", line)}
        assert named == set(deps), (k, named, deps)


@pytest.mark.skipif(shutil.which("git") is None, reason="optional dependency missing: git")
def test_prerequisite_tags_and_parallel_branches(tmp_path):
    """REG needs each direct prerequisite tagged AND merged; C2 ignores baselines on unmerged
    branches."""
    from acceptance.accept import prerequisite_tag_problems
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "a.txt").write_text("a\n", "utf-8")
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "sprint 0")
    _git(repo, "tag", "-a", "acceptance-v1", "-m", "baseline")
    _git(repo, "tag", "sprint-0")
    for name, k in (("track-a", 1), ("track-c", 7)):  # two tracks in parallel
        _git(repo, "switch", "-q", "-c", name, "main")
        (repo / f"s{k}.txt").write_text(f"{k}\n", "utf-8")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-qm", f"sprint {k}")
        _git(repo, "tag", f"sprint-{k}")
    _git(repo, "switch", "-q", "track-a")
    _git(repo, "tag", "-a", "acceptance-v2", "-m", "made on track A")
    _git(repo, "switch", "-q", "track-c")
    assert prerequisite_tag_problems(Context(root=repo, sprint=7)) == []
    assert checks_common.latest_acceptance_tag(repo) == "acceptance-v1"  # v2 not merged here
    probs = prerequisite_tag_problems(Context(root=repo, sprint=8))  # needs 2 and 7
    assert probs == ["tag sprint-2 missing (sprint 2 was not accepted and tagged)"]
    _git(repo, "switch", "-q", "-c", "track-b", "main")
    probs = prerequisite_tag_problems(Context(root=repo, sprint=2))  # sprint-1 on another branch
    assert len(probs) == 1 and "not merged into this branch" in probs[0]
    _git(repo, "merge", "-q", "--no-edit", "track-a")
    assert prerequisite_tag_problems(Context(root=repo, sprint=2)) == []
    assert checks_common.latest_acceptance_tag(repo) == "acceptance-v2"


def test_required_tests_exist():
    listed = checks_common.read_required(RUNNER / "required_tests.txt")
    for _, nodeid in listed:
        file, name = nodeid.split("::")
        assert f"def {name}(" in (ROOT / file).read_text("utf-8"), nodeid


def _git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                           "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
                          cwd=cwd, capture_output=True)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    return proc.stdout.decode("utf-8")


@pytest.mark.skipif(shutil.which("git") is None, reason="optional dependency missing: git")
def test_protected_files_c2(tmp_path):
    repo = tmp_path / "repo"
    (repo / "acceptance").mkdir(parents=True)
    (repo / "docs").mkdir()
    (repo / "fixtures").mkdir()
    (repo / "acceptance" / "protected.txt").write_text(
        "acceptance/**\ndocs/success-criteria.md above:## Results\nfixtures/** freeze:0\n", "utf-8")
    (repo / "acceptance" / "accept.py").write_text("x = 1\n", "utf-8")
    (repo / "docs" / "success-criteria.md").write_text(
        "- fold agreement >= 95%\n\n## Results\n\nNone yet.\n", "utf-8")
    (repo / "fixtures" / "README.md").write_text("fixtures\n", "utf-8")
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "base")
    _git(repo, "tag", "-a", "acceptance-v1", "-m", "Acceptance baseline")

    def violations(sprint=0):
        return checks_common.protected_violations(repo, sprint, "acceptance-v1")[0]

    assert violations() == []
    crit = repo / "docs" / "success-criteria.md"
    crit.write_text(crit.read_text("utf-8").replace("None yet.", "- RESULT x 1"), "utf-8")
    assert violations() == []  # below ## Results is free
    crit.write_text(crit.read_text("utf-8").replace("95%", "90%"), "utf-8")
    assert violations() == ["docs/success-criteria.md: changed above '## Results'"]
    _git(repo, "checkout", "--", "docs/success-criteria.md")
    (repo / "acceptance" / "accept.py").write_text("x = 2\n", "utf-8")
    assert violations() == ["acceptance/accept.py: modified"]
    _git(repo, "checkout", "--", "acceptance/accept.py")
    (repo / "fixtures" / "new.json").write_text("{}", "utf-8")
    assert violations(0) == []  # additions allowed during sprint 0
    assert any("frozen after sprint 0" in v for v in violations(1))  # needs a new tag
    ctx = Context(root=repo, sprint=0)
    (repo / "fixtures" / "new.json").unlink()
    _git(repo, "tag", "acceptance-v2")  # lightweight and not recorded: refused
    assert run("C2", ctx).status == FAIL


# --------------------------------------------------------------------------- decisions and docs


def test_decisions_apply_only_where_allowed(tmp_path):
    path = tmp_path / "decisions.md"
    path.write_text("- ACCEPT-METRIC S10.1 6: agreed\n- ACCEPT-METRIC S13.2 3: never\n"
                    "ACCEPT-METRIC S9.4 9: no dash, ignored\n", "utf-8")
    d = read_decisions(path)
    assert set(d["accept"]) == {"S10.1", "S13.2"}
    rs = [Result("S10.1", FAIL, value=5.5), Result("S13.2", FAIL, value=1.0),
          Result("S10.1", FAIL, value=7.0)]
    apply_decisions(rs, d)
    assert [r.status for r in rs] == [PASS, FAIL, FAIL]


def test_every_sprint_has_checks_and_a_page():
    for n in range(20):
        ids = [s.id for s in REGISTRY.values() if s.sprint == n]
        assert any(i.startswith("S") for i in ids), n
        page = ROOT / "docs" / "sprints" / f"sprint-{n:02d}.md"
        text = page.read_text("utf-8")
        for i in ids:
            assert f"| {i} |" in text, f"{i} missing from {page.name}"
        for c in range(1, 11):
            assert f"| C{c} |" in text, f"C{c} missing from {page.name}"
        assert f"scripts/accept.sh {n}" in text


def test_success_criteria_are_automated_with_exact_thresholds():
    wanted = {"S13.1": ">= 95% in every bucket", "S13.2": "0",
              "S13.3": "median <= 4 px, p95 <= 16 px",
              "S13.4": "<= 0.01 for every page in every bucket",
              "S14.1": "<= 0.40 for every long page"}
    for cid, target in wanted.items():
        assert REGISTRY[cid].target == target
        assert REGISTRY[cid].full_in_regression


def test_list_command_runs():
    proc = subprocess.run([sys.executable, str(RUNNER / "accept.py"), "list"],
                          capture_output=True, cwd=ROOT)
    assert proc.returncode == 0 and b"S13.2" in proc.stdout and b"C10" in proc.stdout
