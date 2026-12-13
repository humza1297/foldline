# Sprint 19: Offline wheel build, docs and final scorecard

| | |
|---|---|
| Phase | Phase 9: adapters, images, benchmark, wheel |
| Estimated time | 3–4 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprint 18 accepted, tagged (`sprint-18`) and merged into `main`; `scripts/start_sprint.sh 19` checks this |
| Can run in parallel with | none: every other sprint comes before or after it |

## Goal

A foldline wheel builds offline, installs into a fresh environment and gives the same plans; no stubs remain; the docs describe what was built.

## Why it matters

This turns the work into something that can be installed and handed over.

## What it looks like when done

- `python -m pip wheel . --no-deps --no-index --no-build-isolation -w dist` builds
  `foldline-*.whl`. Nothing is published.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-19-....txt
SPRINT 19: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R19.1** The wheel contains the core and `static/foldline.js` and nothing else.
- **R19.2** No `raise NotImplementedError` left in `src/foldline`.
- **R19.3** README and docs updated to describe the finished state honestly.

## Metrics and targets

Every check below is run by `scripts/accept.sh 19` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Offline wheel build | pip wheel . --no-deps --no-index --no-build-isolation (PIP_NO_INDEX=1) | one foldline wheel | S19.1 |
| 2 | Wheel contents | every core subpackage and static/foldline.js; no tests, fixtures or third_party | all present, nothing extra | S19.2 |
| 3 | Wheel installs and runs offline | fresh venv, pip install --no-index the wheel, then 'foldline plan' on 3 pages equals the source tree's plan | 3 of 3 | S19.3 |
| 4 | No stubs left | AST scan of src/foldline for 'raise NotImplementedError' | 0 | S19.4 |
| 5 | Final scorecard still recorded | as S18.7, on the final commit | equal (0.0005) | S19.5 |
| 6 | README is honest | Read README.md: the status section matches the final runner output | yes (manual) | M19.1 |
| 7 | Work moved off the machine | Follow docs/workflow.md 'Moving work off the offline machine'; clone the bundle elsewhere | all tags present (manual) | M19.2 |
| 8 | Reference interpreter | sys.version_info of the runner and engine | 3.12 | C1 |
| 9 | Protected files unchanged | git: working tree vs. the newest annotated acceptance-vN tag (acceptance/protected.txt read from the tag) | 0 changes | C2 |
| 10 | No forbidden dependencies | AST import scan of src/foldline; pyproject dependency lists | 0 problems | C3 |
| 11 | Core imports with the standard library only | subprocess: python -I -S imports every core module, then checks sys.modules | 0 errors | C4 |
| 12 | foldline.js size | file size of src/foldline/static/foldline.js | < 2048 bytes | C5 |
| 13 | ruff | python -m ruff check . | 0 findings | C6 |
| 14 | pytest | python -m pytest (includes the acceptance self-tests) | exit 0 | C7 |
| 15 | No skipped tests for this or a prerequisite sprint | JUnit XML from C7: skip reasons must name a sprint that is neither this one nor one of its prerequisites (acceptance/sprintdeps.py) | 0 skips | C8 |
| 16 | Scaffold tests kept and enabled | acceptance/required_tests.txt against the JUnit XML from C7 | 0 problems | C9 |
| 17 | Work committed | git status --porcelain | clean | C10 |
| 18 | No regressions | every automated check of the prerequisite sprints 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17 and 18 re-run (scaled down; the success criteria at full size); requires tag sprint-18 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 19`. The last line
   must say `SPRINT 19: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - M19.1 README is honest: Read README.md: the status section matches the final runner output (target: yes)
   - M19.2 Work moved off the machine: Follow docs/workflow.md 'Moving work off the offline machine'; clone the bundle elsewhere (target: all tags present)
3. Commit the work (`git add -A` then `git commit -m "Sprint 19: ..."`).
4. Run `scripts/accept.sh 19` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-19`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 19`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- Publishing to PyPI or pushing anywhere (not part of this project).
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 19` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- New features.
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-19.md.
We are doing sprint 19 only: "Offline wheel build, docs and final scorecard", in this folder, on branch work/sprint-19.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 19 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 19 as you go. You are finished only when its last line says
   "SPRINT 19: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, improve docs and examples instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
