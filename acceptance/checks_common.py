"""Checks run in every sprint (C1-C10). PROTECTED FILE."""

from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from acceptance.core import (
    FAIL,
    SKIP,
    Context,
    Result,
    check,
    fail,
    git,
    git_bytes,
    read_decisions,
    verdict,
)
from acceptance.sprintdeps import prerequisites, scope

RUNNER_DIR = Path(__file__).resolve().parent

FORBIDDEN = {
    "html5lib", "lxml", "bs4", "BeautifulSoup", "tinycss2", "tinycss", "cssutils", "cssselect",
    "cssselect2", "fontTools", "fonttools", "freetype", "uharfbuzz", "harfbuzz", "weasyprint",
    "xhtml2pdf", "selectolax", "pyquery", "parsel", "html5_parser", "gumbo", "html5lib_parser",
    "playwright", "selenium", "pyppeteer", "skia", "cairo", "cairocffi", "pango",
}
ADAPTER_ALLOWED = {
    "adapters/django": {"django"},
    "adapters/flask": {"flask", "werkzeug", "jinja2", "markupsafe"},
    "images": {"PIL"},
}


# --------------------------------------------------------------------------- C1


@check("C1", -1, "Reference interpreter", "sys.version_info of the runner and engine", "3.12")
def c1_python(ctx: Context) -> Result:
    v = sys.version_info
    return verdict(
        "C1", (v.major, v.minor) == (3, 12), "Python 3.12", f"Python {v.major}.{v.minor}.{v.micro}",
        "" if (v.major, v.minor) == (3, 12) else "run through scripts/accept.sh, which uses .venv",
    )


# --------------------------------------------------------------------------- C2


def _glob_re(pattern: str) -> re.Pattern[str]:
    out = ""
    i = 0
    while i < len(pattern):
        if pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out + "$")


def parse_protected(text: str) -> list[dict]:
    rules = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        pattern, _, rest = line.partition(" ")
        rule = {"pattern": pattern, "re": _glob_re(pattern), "freeze": None, "above": None}
        rest = rest.strip()
        if rest.startswith("freeze:"):
            rule["freeze"] = int(rest.split(":", 1)[1])
        elif rest.startswith("above:"):
            rule["above"] = rest.split(":", 1)[1]
        rules.append(rule)
    return rules


def latest_acceptance_tag(root: Path) -> str | None:
    """The newest acceptance-vN tag merged into HEAD (tags made on a parallel branch that is
    not merged yet do not count)."""
    code, out = git(root, "tag", "--merged", "HEAD", "-l", "acceptance-v*")
    if code != 0:
        return None
    tags = [t.strip() for t in out.splitlines() if re.fullmatch(r"acceptance-v\d+", t.strip())]
    return max(tags, key=lambda t: int(t.split("-v")[1])) if tags else None


def _above(data: bytes, marker: str) -> bytes:
    text = data.decode("utf-8", "replace").replace("\r\n", "\n")
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line.strip() == marker.strip():
            return "\n".join(lines[:i]).encode()
    return text.encode()


def protected_violations(root: Path, sprint: int, tag: str) -> tuple[list[str], int]:
    """Compare the working tree with the baseline tag. Returns (violations, files checked)."""
    raw = git_bytes(root, "show", f"{tag}:acceptance/protected.txt")
    if raw is None:
        return [f"{tag} has no acceptance/protected.txt"], 0
    rules = parse_protected(raw.decode("utf-8", "replace"))
    tree = git_bytes(root, "ls-tree", "-r", "-z", tag) or b""
    base: dict[str, str] = {}
    for rec in tree.decode("utf-8", "replace").split("\0"):
        if "\t" in rec:
            meta, path = rec.split("\t", 1)
            base[path] = meta.split()[2]
    listing = git_bytes(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard") or b""
    work_paths = sorted(
        {p for p in listing.decode("utf-8", "replace").split("\0") if p and (root / p).is_file()}
    )
    work: dict[str, str] = {}
    if work_paths:
        proc = subprocess.run(
            ["git", "hash-object", "--stdin-paths"],
            cwd=root,
            input="\n".join(work_paths).encode("utf-8"),
            capture_output=True,
        )
        shas = proc.stdout.decode().split()
        work = dict(zip(work_paths, shas))

    def rule_for(path: str):
        for r in rules:
            if r["re"].match(path):
                return r
        return None

    violations: list[str] = []
    checked = 0
    for r in rules:
        if r["freeze"] is not None and r["freeze"] in prerequisites(sprint):
            frozen = [p for p in base if r["re"].match(p) and not p.endswith("README.md")]
            if not frozen:
                violations.append(
                    f"{r['pattern']}: frozen after sprint {r['freeze']}, but {tag} does not "
                    "contain it (the human creates a new acceptance tag after that sprint)"
                )
    for path in sorted(set(base) | set(work)):
        r = rule_for(path)
        if r is None:
            continue
        checked += 1
        in_base, in_work = path in base, path in work
        if r["above"] is not None and in_base and in_work:
            old = git_bytes(root, "show", f"{tag}:{path}") or b""
            new = (root / path).read_bytes()
            if _above(old, r["above"]) != _above(new, r["above"]):
                violations.append(f"{path}: changed above '{r['above']}'")
            continue
        if in_base and in_work:
            if base[path] != work[path]:
                violations.append(f"{path}: modified")
        elif in_base:
            violations.append(f"{path}: deleted")
        else:
            additions_allowed = (r["freeze"] is not None
                                 and r["freeze"] not in prerequisites(sprint))
            if not additions_allowed:
                violations.append(f"{path}: added")
    return violations, checked


@check(
    "C2", -1, "Protected files unchanged",
    "git: working tree vs. the newest annotated acceptance-vN tag (acceptance/protected.txt "
    "read from the tag)", "0 changes",
)
def c2_protected(ctx: Context) -> Result:
    root = ctx.root
    code, _ = git(root, "rev-parse", "--git-dir")
    if code != 0:
        return fail("C2", "0 changes", "not a git repository", "clone the repository (workflow)")
    tag = latest_acceptance_tag(root)
    if tag is None:
        return fail(
            "C2", "0 changes", "no acceptance tag",
            'after the first commit run: git tag -a acceptance-v1 -m "Acceptance baseline"',
        )
    code, kind = git(root, "cat-file", "-t", f"refs/tags/{tag}")
    if kind.strip() != "tag":
        return fail("C2", "0 changes", f"{tag} is not an annotated tag", "use git tag -a")
    n = int(tag.split("-v")[1])
    if n > 1 and tag not in read_decisions(ctx.path("decisions"))["retag"]:
        return fail(
            "C2", "0 changes", f"{tag} not recorded",
            f"docs/decisions.md needs a line: - RETAG {tag} <commit>: <reason>",
        )
    _, info = git(root, "for-each-ref", f"refs/tags/{tag}",
                  "--format=%(taggerdate:iso8601) commit %(*objectname:short)")
    violations, checked = protected_violations(root, ctx.sprint, tag)
    detail = f"baseline {tag} ({info.strip()}), {checked} protected files checked"
    if violations:
        detail += "\n" + "\n".join(violations[:20])
    return verdict("C2", not violations, "0 changes", f"{len(violations)} changes", detail,
                   float(len(violations)))


# --------------------------------------------------------------------------- C3


def import_scan(src: Path) -> list[str]:
    """Imports in src/foldline that break the dependency rules."""
    problems: list[str] = []
    stdlib = set(sys.stdlib_module_names)
    pkg = src / "foldline"
    for path in sorted(pkg.rglob("*.py")):
        rel = path.relative_to(pkg).as_posix()
        allowed: set[str] = set()
        for prefix, names in ADAPTER_ALLOWED.items():
            if rel.startswith(prefix + "/"):
                allowed = names
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        except SyntaxError as exc:
            problems.append(f"{rel}: syntax error {exc.msg}")
            continue
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module.split(".")[0]]
            elif isinstance(node, ast.Call):
                fn = node.func
                fname = fn.id if isinstance(fn, ast.Name) else getattr(fn, "attr", "")
                if fname in ("__import__", "import_module"):
                    arg = node.args[0] if node.args else None
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        names = [arg.value.split(".")[0]]
                    else:
                        problems.append(f"{rel}:{node.lineno}: dynamic import is not allowed")
            for name in names:
                if name == "foldline" or name in stdlib or name in allowed:
                    continue
                why = "forbidden library" if name in FORBIDDEN else "third-party import"
                if name in ("django", "flask"):
                    why = "framework import outside adapters/"
                problems.append(f"{rel}:{node.lineno}: {why} '{name}'")
    return problems


def pyproject_problems(root: Path) -> list[str]:
    path = root / "pyproject.toml"
    if not path.is_file():
        return ["pyproject.toml missing"]
    import tomllib

    data = tomllib.loads(path.read_text(encoding="utf-8"))
    project = data.get("project", {})
    problems = []
    if project.get("dependencies"):
        problems.append(f"pyproject dependencies must stay empty: {project['dependencies']}")
    allowed = {"django", "flask", "pillow", "playwright", "pytest", "ruff"}
    for extra, reqs in project.get("optional-dependencies", {}).items():
        for req in reqs:
            name = re.split(r"[<>=!~;\[ ]", req, maxsplit=1)[0].strip().lower()
            if name not in allowed:
                problems.append(f"new dependency '{name}' in extra '{extra}'")
    return problems


@check("C3", -1, "No forbidden dependencies",
       "AST import scan of src/foldline; pyproject dependency lists", "0 problems")
def c3_imports(ctx: Context) -> Result:
    problems = import_scan(ctx.path("src")) + pyproject_problems(ctx.root)
    return verdict("C3", not problems, "0 problems", f"{len(problems)} problems",
                   "\n".join(problems[:20]))


# --------------------------------------------------------------------------- C4

CORE_IMPORT_CODE = r"""
import json, sys, sysconfig, pkgutil, importlib
sys.path.insert(0, sys.argv[1])
import foldline
names = ["foldline"]
for m in pkgutil.walk_packages(foldline.__path__, "foldline."):
    # adapters may import django/flask; __main__ would run the command line
    if m.name.startswith("foldline.adapters") or m.name.endswith(".__main__"):
        continue
    names.append(m.name)
errors = []
for n in names:
    try:
        importlib.import_module(n)
    except BaseException as exc:  # SystemExit included: importing must never exit
        errors.append(f"{n}: {type(exc).__name__}: {exc}")
import os
paths = sysconfig.get_paths()
norm = lambda p: os.path.normcase(os.path.abspath(p))
std = [norm(paths["stdlib"]), norm(paths["platstdlib"]),
       norm(os.path.join(sys.base_prefix, "DLLs"))]
src = norm(sys.argv[1])
outside = []
for name, mod in list(sys.modules.items()):
    f = getattr(mod, "__file__", None)
    if not f or name == "__main__":
        continue
    if not any(norm(f).startswith(p) for p in std + [src]):
        outside.append(f"{name}: {f}")
print(json.dumps({"modules": len(names), "errors": errors, "outside": outside}))
"""


@check("C4", -1, "Core imports with the standard library only",
       "subprocess: python -I -S imports every core module, then checks sys.modules",
       "0 errors")
def c4_core_import(ctx: Context) -> Result:
    proc = subprocess.run(
        [ctx.python, "-I", "-S", "-c", CORE_IMPORT_CODE, str(ctx.path("src").resolve())],
        capture_output=True,
    )
    try:
        data = json.loads(proc.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return fail("C4", "0 errors", "import crashed",
                    proc.stderr.decode("utf-8", "replace")[-500:])
    problems = data["errors"] + [f"non-stdlib module loaded: {o}" for o in data["outside"]]
    return verdict("C4", not problems, "0 errors",
                   f"{len(problems)} errors in {data['modules']} modules", "\n".join(problems[:20]))


# --------------------------------------------------------------------------- C5


@check("C5", -1, "foldline.js size", "file size of src/foldline/static/foldline.js",
       "< 2048 bytes")
def c5_js(ctx: Context) -> Result:
    path = ctx.path("src") / "foldline" / "static" / "foldline.js"
    if not path.is_file():
        return fail("C5", "< 2048 bytes", "missing")
    size = path.stat().st_size
    return verdict("C5", size < 2048, "< 2048 bytes", f"{size} bytes", value=float(size))


# --------------------------------------------------------------------------- C6


@check("C6", -1, "ruff", "python -m ruff check .", "0 findings")
def c6_ruff(ctx: Context) -> Result:
    probe = subprocess.run([ctx.python, "-m", "ruff", "--version"], capture_output=True)
    if probe.returncode != 0:
        return Result("C6", SKIP, "0 findings", "ruff not installed",
                      "tool missing; CI covers it. scripts/setup_offline.sh installs it")
    proc = subprocess.run([ctx.python, "-m", "ruff", "check", "."], cwd=ctx.root,
                          capture_output=True)
    out = proc.stdout.decode("utf-8", "replace").strip()
    return verdict("C6", proc.returncode == 0, "0 findings",
                   "clean" if proc.returncode == 0 else "findings",
                   "" if proc.returncode == 0 else "\n".join(out.splitlines()[-20:]))


# --------------------------------------------------------------------------- C7-C9


def run_pytest(ctx: Context) -> dict:
    """Run pytest once per runner invocation; parse JUnit XML."""
    if "pytest" in ctx.cache:
        return ctx.cache["pytest"]
    probe = subprocess.run([ctx.python, "-m", "pytest", "--version"], capture_output=True)
    if probe.returncode != 0:
        ctx.cache["pytest"] = {"missing": True}
        return ctx.cache["pytest"]
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "junit.xml"
        proc = subprocess.run(
            [ctx.python, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={xml}",
             "-o", "junit_family=xunit2"],
            cwd=ctx.root, capture_output=True, timeout=3600,
        )
        cases = parse_junit(xml.read_bytes()) if xml.is_file() else []
    out = proc.stdout.decode("utf-8", "replace").strip().splitlines()
    ctx.cache["pytest"] = {"missing": False, "code": proc.returncode, "cases": cases,
                           "tail": out[-15:]}
    return ctx.cache["pytest"]


def parse_junit(data: bytes) -> list[dict]:
    """Testcases as {nodeid, outcome, message} (outcome: passed/failed/skipped)."""
    cases = []
    for tc in ET.fromstring(data).iter("testcase"):
        classname, name = tc.get("classname", ""), tc.get("name", "")
        parts = classname.split(".")
        # Module-level tests: classname "tests.test_x" -> tests/test_x.py::name
        nodeid = "/".join(parts) + ".py::" + name
        if len(parts) >= 2 and parts[-1][:1].isupper():
            nodeid = "/".join(parts[:-1]) + ".py::" + parts[-1] + "::" + name
        outcome, message = "passed", ""
        for child in tc:
            if child.tag in ("failure", "error"):
                outcome, message = "failed", child.get("message", "")
            elif child.tag == "skipped":
                outcome, message = "skipped", child.get("message", "")
        cases.append({"nodeid": nodeid, "outcome": outcome, "message": message})
    return cases


@check("C7", -1, "pytest", "python -m pytest (includes the acceptance self-tests)",
       "exit 0")
def c7_pytest(ctx: Context) -> Result:
    res = run_pytest(ctx)
    if res.get("missing"):
        return fail("C7", "exit 0", "pytest not installed", "run scripts/setup_offline.sh")
    cases = res["cases"]
    failed = [c["nodeid"] for c in cases if c["outcome"] == "failed"]
    measured = (f"exit {res['code']}: {sum(c['outcome'] == 'passed' for c in cases)} passed, "
                f"{len(failed)} failed, {sum(c['outcome'] == 'skipped' for c in cases)} skipped")
    detail = "\n".join(failed[:15]) if failed else ""
    if res["code"] != 0 and not failed:
        detail = "\n".join(res["tail"])
    return verdict("C7", res["code"] == 0, "exit 0", measured, detail)


def skip_violations(cases: list[dict], sprint: int) -> list[str]:
    """Skips that name sprint N or one of its prerequisites are violations; skips that name a
    later or parallel sprint are allowed."""
    done = scope(sprint)
    bad = []
    for c in cases:
        if c["outcome"] != "skipped":
            continue
        m = re.search(r"sprint (\d+)", c["message"])
        if m:
            if int(m.group(1)) in done:
                bad.append(f"{c['nodeid']}: skipped ({c['message'][:80]})")
        elif "optional dependency missing" in c["message"] and not {16, 17} & done:
            continue
        else:
            bad.append(f"{c['nodeid']}: skipped without a later sprint ({c['message'][:80]})")
    return bad


@check("C8", -1, "No skipped tests for this or a prerequisite sprint",
       "JUnit XML from C7: skip reasons must name a sprint that is neither this one nor one of "
       "its prerequisites (acceptance/sprintdeps.py)", "0 skips")
def c8_skips(ctx: Context) -> Result:
    res = run_pytest(ctx)
    if res.get("missing"):
        return fail("C8", "0 skips", "pytest not installed")
    bad = skip_violations(res["cases"], ctx.sprint)
    return verdict("C8", not bad, "0 skips", f"{len(bad)} skips", "\n".join(bad[:20]))


def read_required(path: Path) -> list[tuple[int, str]]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            sprint, nodeid = line.split(None, 1)
            out.append((int(sprint), nodeid.strip()))
    return out


def required_violations(cases: list[dict], required: list[tuple[int, str]], sprint: int):
    by_id = {c["nodeid"]: c for c in cases}
    bad = []
    for k, nodeid in required:
        c = by_id.get(nodeid)
        if c is None:
            bad.append(f"{nodeid}: missing (sprint {k} test was deleted or renamed)")
        elif k in scope(sprint) and c["outcome"] != "passed":
            bad.append(f"{nodeid}: {c['outcome']} (required to pass once sprint {k} is done)")
    return bad


@check("C9", -1, "Scaffold tests kept and enabled",
       "acceptance/required_tests.txt against the JUnit XML from C7", "0 problems")
def c9_required(ctx: Context) -> Result:
    res = run_pytest(ctx)
    if res.get("missing"):
        return fail("C9", "0 problems", "pytest not installed")
    required = read_required(RUNNER_DIR / "required_tests.txt")
    bad = required_violations(res["cases"], required, ctx.sprint)
    return verdict("C9", not bad, "0 problems",
                   f"{len(bad)} problems in {len(required)} required tests", "\n".join(bad[:20]))


# --------------------------------------------------------------------------- C10


@check("C10", -1, "Work committed", "git status --porcelain", "clean")
def c10_committed(ctx: Context) -> Result:
    if shutil.which("git") is None:
        return fail("C10", "clean", "git not found")
    code, out = git(ctx.root, "status", "--porcelain", "--untracked-files=all")
    if code != 0:
        return fail("C10", "clean", "not a git repository")
    lines = [ln for ln in out.splitlines() if ln.strip()]
    return verdict("C10", not lines, "clean", f"{len(lines)} uncommitted files",
                   "\n".join(lines[:10]) + ("\ncommit, then run the runner again" if lines else ""))


def failed(results: list[Result]) -> list[Result]:
    return [r for r in results if r.status == FAIL]
