"""Shared machinery of the acceptance runner: results, context, engine driver,
check registry, git helpers and the human's decisions file.

PROTECTED FILE. See acceptance/README.md.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

PASS, FAIL, SKIP, INFO, MANUAL = "PASS", "FAIL", "SKIP", "INFO", "MANUAL"

BUCKETS: dict[str, tuple[int, int]] = {
    "360x800": (360, 800),
    "768x1024": (768, 1024),
    "1440x900": (1440, 900),
}
MOBILE = "360x800"
FIXED_SEED = 20261212


# --------------------------------------------------------------------------- results


@dataclasses.dataclass
class Result:
    """The outcome of one check."""

    id: str
    status: str
    target: str = ""
    measured: str = ""
    detail: str = ""
    value: float | None = None  # numeric measurement, used by ACCEPT-METRIC decisions

    def lines(self) -> list[str]:
        head = f"[{self.status}] {self.id}"
        out = [f"{head:<16} target: {self.target}  |  measured: {self.measured}"]
        if self.detail:
            for d in self.detail.splitlines()[:25]:
                out.append(f"{'':16} {d}")
        return out

    def to_json(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def ok(id: str, target: str, measured: str, detail: str = "", value: float | None = None):
    return Result(id, PASS, target, measured, detail, value)


def fail(id: str, target: str, measured: str, detail: str = "", value: float | None = None):
    return Result(id, FAIL, target, measured, detail, value)


def verdict(
    id: str, passed: bool, target: str, measured: str, detail: str = "", value: float | None = None
) -> Result:
    return Result(id, PASS if passed else FAIL, target, measured, detail, value)


def pct(n: int, d: int) -> float:
    return 100.0 * n / d if d else 0.0


# --------------------------------------------------------------------------- registry


@dataclasses.dataclass
class Spec:
    """A registered check. ``sprint`` -1 means every sprint (C1-C10)."""

    id: str
    sprint: int
    metric: str
    how: str
    target: str
    func: Callable[[Context], Result | list[Result]] | None = None
    manual: bool = False
    zero_defect: bool = False  # inputs seeded from the commit; never waivable
    better: str | None = None  # "higher" / "lower": allows ACCEPT-METRIC decisions
    full_in_regression: bool = False  # success criteria: never scaled down


REGISTRY: dict[str, Spec] = {}


def check(
    id: str,
    sprint: int,
    metric: str,
    how: str,
    target: str,
    *,
    zero_defect: bool = False,
    better: str | None = None,
    full_in_regression: bool = False,
):
    """Register an automated check."""

    def deco(fn):
        if id in REGISTRY:
            raise RuntimeError(f"duplicate check id {id}")
        REGISTRY[id] = Spec(
            id, sprint, metric, how, target, fn, False, zero_defect, better, full_in_regression
        )
        return fn

    return deco


def manual(id: str, sprint: int, metric: str, how: str, target: str) -> None:
    """Register a manual check (done by the human, never requiring code)."""
    if id in REGISTRY:
        raise RuntimeError(f"duplicate check id {id}")
    REGISTRY[id] = Spec(id, sprint, metric, how, target, None, True)


def id_key(check_id: str) -> tuple:
    m = re.match(r"([A-Z]+)(\d+)(?:\.(\d+))?$", check_id)
    if not m:
        return (check_id, 0, 0)
    order = {"C": 0, "S": 1, "M": 2, "REG": 3}.get(m.group(1), 9)
    return (order, int(m.group(2)), int(m.group(3) or 0))


def specs_for(sprint: int, *, manual_only: bool = False, automated_only: bool = False):
    out = [s for s in REGISTRY.values() if s.sprint == sprint]
    if manual_only:
        out = [s for s in out if s.manual]
    if automated_only:
        out = [s for s in out if not s.manual]
    return sorted(out, key=lambda s: id_key(s.id))


# --------------------------------------------------------------------------- engine


class EngineError(Exception):
    """The engine crashed, timed out or answered something malformed (always FAIL)."""


class EngineNotImplemented(EngineError):
    """The engine exited 4 (not implemented)."""


class EngineUnsupported(EngineError):
    """The engine exited 3 (explicit 'unsupported')."""


class Engine:
    """Runs engine commands as subprocesses, exactly as docs/interfaces.md defines."""

    def __init__(self, cmd: list[str], cwd: Path, src: Path) -> None:
        self.cmd = cmd
        self.cwd = cwd
        self.src = src

    def env(self) -> dict[str, str]:
        env = dict(os.environ)
        env["PYTHONPATH"] = str(self.src) + (
            os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
        )
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        env["PYTHONHASHSEED"] = "0"
        return env

    def run(self, args: list[str], stdin: bytes | None = None, timeout: float = 300.0) -> bytes:
        try:
            proc = subprocess.run(
                self.cmd + [str(a) for a in args],
                input=stdin if stdin is not None else b"",
                capture_output=True,
                cwd=self.cwd,
                env=self.env(),
                timeout=timeout,
            )
        except subprocess.TimeoutExpired as exc:
            raise EngineError(f"timed out after {timeout:.0f}s: {' '.join(args[:2])}") from exc
        except OSError as exc:
            raise EngineError(f"could not start the engine: {exc}") from exc
        if proc.returncode == 0:
            return proc.stdout
        err = proc.stderr.decode("utf-8", "replace").strip().splitlines()
        tail = " / ".join(err[-2:]) if err else "(no message)"
        what = " ".join(str(a) for a in args[:1])
        if proc.returncode == 4:
            raise EngineNotImplemented(f"engine '{what}' is not implemented yet: {tail}")
        if proc.returncode == 3:
            raise EngineUnsupported(f"engine '{what}' answered unsupported: {tail}")
        raise EngineError(f"engine '{what}' failed with exit {proc.returncode}: {tail}")

    def json(self, args: list[str], stdin: bytes | None = None, timeout: float = 300.0) -> Any:
        out = self.run(args, stdin, timeout)
        try:
            return json.loads(out.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise EngineError(f"engine '{args[0]}' printed malformed JSON: {exc}") from exc

    def batch(self, args: list[str], items: list[Any], timeout: float = 900.0) -> list[Any]:
        payload = "".join(json.dumps(i, ensure_ascii=True) + "\n" for i in items).encode()
        out = self.run(args, payload, timeout)
        try:
            text = out.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise EngineError(f"engine '{args[0]}' printed invalid UTF-8") from exc
        lines = [ln for ln in text.splitlines() if ln.strip()]
        if len(lines) != len(items):
            raise EngineError(
                f"engine '{args[0]}' answered {len(lines)} lines for {len(items)} inputs"
            )
        try:
            return [json.loads(ln) for ln in lines]
        except json.JSONDecodeError as exc:
            raise EngineError(f"engine '{args[0]}' printed a malformed JSON line: {exc}") from exc


# --------------------------------------------------------------------------- context


@dataclasses.dataclass
class Context:
    """Everything a check may use. Paths can be overridden (self-tests use synthetic data)."""

    root: Path
    sprint: int
    quick: bool = False
    engine_cmd: list[str] | None = None
    python: str = sys.executable
    paths: dict[str, Path] = dataclasses.field(default_factory=dict)
    harness_cmd: dict[str, list[str]] = dataclasses.field(default_factory=dict)
    cache: dict[Any, Any] = dataclasses.field(default_factory=dict)
    commit_override: str | None = None

    DEFAULT_PATHS = {
        "fixtures": "fixtures",
        "testpages": "testpages",
        "fonts": "fonts",
        "third_party": "third_party",
        "golden_refs": "references/golden",
        "src": "src",
        "results": "harness/results/accept",
        "decisions": "docs/decisions.md",
        "success": "docs/success-criteria.md",
        "data": "acceptance/data",
        "sprint_docs": "docs/sprints",
    }

    def path(self, name: str) -> Path:
        if name in self.paths:
            return Path(self.paths[name])
        return self.root / self.DEFAULT_PATHS[name]

    def engine(self) -> Engine:
        cmd = self.engine_cmd or [self.python, "-m", "foldline.cli"]
        return Engine(cmd, self.root, self.path("src"))

    def harness(self, name: str) -> list[str]:
        if name in self.harness_cmd:
            return list(self.harness_cmd[name])
        return [self.python, str(self.root / "harness" / f"{name}.py")]

    def commit(self) -> str | None:
        if self.commit_override is not None:
            return self.commit_override
        if "commit" not in self.cache:
            code, out = git(self.root, "rev-parse", "HEAD")
            self.cache["commit"] = out.strip() if code == 0 else None
        return self.cache["commit"]

    def seed(self, check_id: str, zero_defect: bool) -> int:
        """Fixed seed, or one derived from the commit for zero-defect checks."""
        basis = f"{self.commit() or 'uncommitted'}:{check_id}" if zero_defect else check_id
        digest = hashlib.sha256(basis.encode()).hexdigest()
        return (int(digest[:15], 16) ^ (0 if zero_defect else FIXED_SEED)) & ((1 << 62) - 1)

    def scaled(self, items: list, quick_n: int) -> list:
        """All items, or an evenly spread sample of ``quick_n`` in quick (regression) mode."""
        if not self.quick or len(items) <= quick_n:
            return list(items)
        step = len(items) / quick_n
        return [items[int(i * step)] for i in range(quick_n)]

    def with_quick(self, quick: bool) -> Context:
        return dataclasses.replace(self, quick=quick)


# --------------------------------------------------------------------------- git


def git(root: Path, *args: str, stdin: bytes | None = None) -> tuple[int, str]:
    """Run git, decoding output as UTF-8 explicitly."""
    try:
        proc = subprocess.run(
            ["git", "-c", "core.quotepath=off", *args],
            cwd=root,
            input=stdin,
            capture_output=True,
        )
    except OSError as exc:
        return 127, str(exc)
    out = proc.stdout.decode("utf-8", "replace")
    if proc.returncode != 0:
        out = out + proc.stderr.decode("utf-8", "replace")
    return proc.returncode, out


def git_bytes(root: Path, *args: str) -> bytes | None:
    try:
        proc = subprocess.run(["git", *args], cwd=root, capture_output=True)
    except OSError:
        return None
    return proc.stdout if proc.returncode == 0 else None


# --------------------------------------------------------------------------- decisions

ACCEPT_RE = re.compile(r"^- ACCEPT-METRIC (\S+) (-?\d+(?:\.\d+)?): (.+)$")
RETAG_RE = re.compile(r"^- RETAG (acceptance-v\d+) ([0-9a-f]{7,40}): (.+)$")


def read_decisions(path: Path) -> dict[str, dict[str, tuple[str, str]]]:
    """Parse docs/decisions.md. Only lines in the two documented formats count."""
    accept: dict[str, tuple[str, str]] = {}
    retag: dict[str, tuple[str, str]] = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            m = ACCEPT_RE.match(line)
            if m:
                accept[m.group(1)] = (m.group(2), m.group(3))
                continue
            m = RETAG_RE.match(line)
            if m:
                retag[m.group(1)] = (m.group(2), m.group(3))
    return {"accept": accept, "retag": retag}


def apply_decisions(results: list[Result], decisions: dict) -> None:
    """Turn a FAIL into PASS when the human accepted that measured value (see workflow.md)."""
    for r in results:
        spec = REGISTRY.get(r.id)
        if r.status != FAIL or spec is None or spec.zero_defect or not spec.better:
            continue
        if r.value is None or r.id not in decisions["accept"]:
            continue
        value, reason = decisions["accept"][r.id]
        accepted = float(value)
        good = r.value >= accepted if spec.better == "higher" else r.value <= accepted
        if good:
            r.status = PASS
            r.detail = (r.detail + "\n" if r.detail else "") + (
                f"accepted by human decision in docs/decisions.md (value {value}): {reason}"
            )


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
