"""The acceptance runner: decides whether sprint N is done.

    python acceptance/accept.py N              run every check for sprint N
    python acceptance/accept.py N --only S3.1  run one check (for investigating; never accepts)
    python acceptance/accept.py list [N]       print every check
    python acceptance/accept.py try-page PAGE BUCKET [--demo-planted]
    python acceptance/accept.py try-plan PAGE BUCKET
    python acceptance/accept.py try-text TEXT WIDTH [--size PX]
    python acceptance/accept.py try-stream PAGE BUCKET
    python acceptance/accept.py font-info FONT

Humans use the wrappers in scripts/ (accept.sh, try_page.sh, ...). The runner
talks to foldline only through the command line in docs/interfaces.md and
trusts only frozen references and its own computations (acceptance/README.md).

PROTECTED FILE.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
import time
import traceback
from pathlib import Path

RUNNER_DIR = Path(__file__).resolve().parent
if str(RUNNER_DIR.parent) not in sys.path:
    sys.path.insert(0, str(RUNNER_DIR.parent))

from acceptance import checks_common, checks_early, checks_late  # noqa: E402,F401
from acceptance.core import (  # noqa: E402
    FAIL,
    INFO,
    PASS,
    REGISTRY,
    Context,
    EngineError,
    EngineNotImplemented,
    Result,
    apply_decisions,
    git,
    read_decisions,
    specs_for,
)
from acceptance.refs import RefError  # noqa: E402
from acceptance.sprintdeps import (  # noqa: E402
    DEPENDS,
    LAST_SPRINT,
    can_run_alongside,
    prerequisites,
)


def run_spec(spec, ctx: Context) -> list[Result]:
    try:
        out = spec.func(ctx)
        return out if isinstance(out, list) else [out]
    except EngineNotImplemented as exc:
        return [Result(spec.id, FAIL, spec.target, "not implemented", str(exc))]
    except EngineError as exc:
        return [Result(spec.id, FAIL, spec.target, "engine error", str(exc))]
    except RefError as exc:
        return [Result(spec.id, FAIL, spec.target, "reference missing", str(exc))]
    except Exception as exc:  # noqa: BLE001 - fail-safe: any crash is a FAIL
        tb = traceback.format_exc().strip().splitlines()
        return [Result(spec.id, FAIL, spec.target, "check crashed",
                       f"{type(exc).__name__}: {exc}\n" + "\n".join(tb[-4:]))]


def prerequisite_tag_problems(ctx: Context) -> list[str]:
    """Each direct prerequisite must be tagged sprint-K and merged into the commit judged."""
    problems = []
    for k in DEPENDS[ctx.sprint]:
        tag = f"sprint-{k}"
        code, out = git(ctx.root, "tag", "-l", tag)
        if code != 0 or not out.strip():
            problems.append(f"tag {tag} missing (sprint {k} was not accepted and tagged)")
            continue
        code, _ = git(ctx.root, "merge-base", "--is-ancestor", f"refs/tags/{tag}", "HEAD")
        if code != 0:
            problems.append(f"tag {tag} is not merged into this branch "
                            f"(merge the accepted sprint {k} first: docs/workflow.md)")
    return problems


def regression(ctx: Context, decisions: dict, echo) -> Result:
    if not DEPENDS[ctx.sprint]:
        return Result("REG", INFO, "prerequisite sprints still pass", "no prerequisites")
    problems = prerequisite_tag_problems(ctx)
    quick = ctx.with_quick(True)
    n = 0
    for k in sorted(prerequisites(ctx.sprint)):
        for spec in specs_for(k, automated_only=True):
            t0 = time.perf_counter()
            results = run_spec(spec, ctx if spec.full_in_regression else quick)
            apply_decisions(results, decisions)
            n += 1
            for r in results:
                if r.status == FAIL:
                    problems.append(f"{r.id}: {r.measured}")
            echo(f"    regression {spec.id}: {results[0].status} ({time.perf_counter() - t0:.1f}s)")
    return Result("REG", FAIL if problems else PASS, "prerequisite sprints still pass",
                  f"{len(problems)} problems in {n} re-checked checks", "\n".join(problems[:30]))


def header(ctx: Context) -> list[str]:
    from acceptance.checks_common import latest_acceptance_tag

    tag = latest_acceptance_tag(ctx.root) or "none"
    v = sys.version_info
    return [
        f"foldline acceptance runner - sprint {ctx.sprint}",
        f"runner:   {RUNNER_DIR}",
        f"project:  {ctx.root}",
        f"python:   {v.major}.{v.minor}.{v.micro} ({sys.executable})",
        f"commit:   {ctx.commit() or 'none'}",
        f"baseline: {tag}",
        f"started:  {_dt.datetime.now().isoformat(timespec='seconds')}",
        "",
    ]


def run_sprint(ctx: Context, only: str | None = None, echo=print) -> tuple[list[Result], bool]:
    for line in header(ctx):
        echo(line)
    decisions = read_decisions(ctx.path("decisions"))
    specs = specs_for(-1) + specs_for(ctx.sprint, automated_only=True)
    if only:
        specs = [REGISTRY[only]] if only in REGISTRY else []
    results: list[Result] = []
    for spec in specs:
        t0 = time.perf_counter()
        rs = run_spec(spec, ctx)
        apply_decisions(rs, decisions)
        for r in rs:
            for line in r.lines():
                echo(line)
        echo(f"{'':16} ({time.perf_counter() - t0:.1f}s)")
        results += rs
    if not only:
        reg = regression(ctx, decisions, echo)
        for line in reg.lines():
            echo(line)
        results.append(reg)
    accepted = not only and bool(results) and not any(r.status == FAIL for r in results)
    manuals = specs_for(ctx.sprint, manual_only=True)
    echo("")
    for m in manuals:
        echo(f"[MANUAL] {m.id:<9} {m.metric}: {m.how} -> {m.target}")
    counts = {s: sum(r.status == s for r in results) for s in ("PASS", "FAIL", "SKIP", "INFO")}
    echo("")
    echo("summary: " + ", ".join(f"{v} {k}" for k, v in counts.items()))
    return results, accepted


def verdict_line(sprint: int, accepted: bool, only: str | None) -> str:
    if only:
        return f"SPRINT {sprint}: NOT ACCEPTED (--only runs a single check)"
    return f"SPRINT {sprint}: " + ("AUTOMATED CHECKS ACCEPTED" if accepted else "NOT ACCEPTED")


def save_report(ctx: Context, lines: list[str], results: list[Result]) -> Path:
    out = ctx.path("results")
    out.mkdir(parents=True, exist_ok=True)
    stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = out / f"sprint-{ctx.sprint:02d}-{stamp}.txt"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    path.with_suffix(".json").write_text(json.dumps([r.to_json() for r in results], indent=1),
                                         encoding="utf-8")
    return path


def cmd_list(sprint: int | None) -> int:
    sprints = [sprint] if sprint is not None else [-1] + list(range(LAST_SPRINT + 1))
    for k in sprints:
        specs = specs_for(k)
        if not specs:
            continue
        if k == -1:
            print("Every sprint")
        else:
            needs = ", ".join(map(str, DEPENDS[k])) or "nothing"
            beside = ", ".join(map(str, can_run_alongside(k))) or "none"
            print(f"Sprint {k}  (needs: {needs}; can run alongside: {beside})")
        for s in specs:
            kind = "MANUAL " if s.manual else ""
            print(f"  {s.id:<7} {kind}{s.metric}: target {s.target}")
            print(f"  {'':7} how: {s.how}")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if argv and argv[0] in ("list", "try-page", "try-plan", "try-text", "try-stream",
                            "font-info"):
        from acceptance import tools

        p = argparse.ArgumentParser(prog="accept.py")
        p.add_argument("command")
        p.add_argument("args", nargs="*")
        p.add_argument("--root", default=str(RUNNER_DIR.parent))
        p.add_argument("--demo-planted", action="store_true")
        p.add_argument("--size", type=float, default=16.0)
        a = p.parse_args(argv)
        if a.command == "list":
            return cmd_list(int(a.args[0]) if a.args else None)
        ctx = Context(root=Path(a.root).resolve(), sprint=LAST_SPRINT)
        return tools.dispatch(ctx, a.command, a.args, a)
    p = argparse.ArgumentParser(prog="accept.py", description=__doc__.splitlines()[0])
    p.add_argument("sprint", type=int)
    p.add_argument("--root", default=str(RUNNER_DIR.parent), help="the foldline checkout")
    p.add_argument("--only", help="run a single check id")
    p.add_argument("--engine", help="engine command (self-tests only)")
    a = p.parse_args(argv)
    if not 0 <= a.sprint <= LAST_SPRINT:
        p.error(f"sprint must be 0..{LAST_SPRINT}")
    ctx = Context(root=Path(a.root).resolve(), sprint=a.sprint,
                  engine_cmd=a.engine.split() if a.engine else None)
    ctx.paths["data"] = RUNNER_DIR / "data"
    lines: list[str] = []

    def echo(line: str) -> None:
        lines.append(line)
        print(line, flush=True)

    results, accepted = run_sprint(ctx, a.only, echo)
    final = verdict_line(ctx.sprint, accepted, a.only)
    path = save_report(ctx, lines + [final], results)
    print(f"report saved to {path}")
    print(final, flush=True)
    return 0 if accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
