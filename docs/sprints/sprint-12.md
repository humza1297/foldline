# Sprint 12: Unsupported-feature detector

| | |
|---|---|
| Phase | Phase 6: flexbox subset and unsupported-feature detector |
| Estimated time | 3–5 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprint 9 accepted, tagged (`sprint-9`) and merged into `main`; `scripts/start_sprint.sh 12` checks this |
| Can run in parallel with | sprints 8, 10 and 11 |

## Goal

Everything the engine cannot predict (grid, floats, positioning, transforms, script-driven sizing, unknown CSS) is detected, so a confident wrong fold prediction never happens.

## Why it matters

This is the safety net behind 'refuse to defer when unsure': a wrong guess may cost speed but must never cost stability.

## What it looks like when done

- `layout` marks every unsupported element (and its descendants) `predictable: false`.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-12-....txt
SPRINT 12: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R12.1** Implement `src/foldline/layout/unsupported.py` with the reasons in `docs/interfaces.md`.
- **R12.2** Pages whose DOM is built by scripts are refused as a whole (`page-refused`).
- **R12.3** Unskip and pass `tests/test_layout.py::test_unsupported_detector`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 12` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | No confident wrong fold prediction | elements above the fold in the reference but predictable and predicted below it (or missing), every page and bucket | 0 (zero-defect, seed from the commit) | S12.1 |
| 2 | Unsupported features flagged | elements whose reference style is grid/inline-grid or float, and the manifest's js_sized ids, are predictable=false | 100% of such elements | S12.2 |
| 3 | Injected unsupported CSS is flagged | 200 pages with an unsupported style injected into one block element (seed from the commit); that element (matched by src_start) and its descendants must be predictable=false | 200 of 200 (zero-defect, seed from the commit) | S12.3 |
| 4 | Pages whose DOM is built by scripts are refused | on 'js-dom' pages the html element is predictable=false | 100% of page x bucket | S12.4 |
| 5 | Reference interpreter | sys.version_info of the runner and engine | 3.12 | C1 |
| 6 | Protected files unchanged | git: working tree vs. the newest annotated acceptance-vN tag (acceptance/protected.txt read from the tag) | 0 changes | C2 |
| 7 | No forbidden dependencies | AST import scan of src/foldline; pyproject dependency lists | 0 problems | C3 |
| 8 | Core imports with the standard library only | subprocess: python -I -S imports every core module, then checks sys.modules | 0 errors | C4 |
| 9 | foldline.js size | file size of src/foldline/static/foldline.js | < 2048 bytes | C5 |
| 10 | ruff | python -m ruff check . | 0 findings | C6 |
| 11 | pytest | python -m pytest (includes the acceptance self-tests) | exit 0 | C7 |
| 12 | No skipped tests for this or a prerequisite sprint | JUnit XML from C7: skip reasons must name a sprint that is neither this one nor one of its prerequisites (acceptance/sprintdeps.py) | 0 skips | C8 |
| 13 | Scaffold tests kept and enabled | acceptance/required_tests.txt against the JUnit XML from C7 | 0 problems | C9 |
| 14 | Work committed | git status --porcelain | clean | C10 |
| 15 | No regressions | every automated check of the prerequisite sprints 0, 1, 2, 3, 4, 5, 6, 7 and 9 re-run (scaled down; the success criteria at full size); requires tag sprint-9 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 12`. The last line
   must say `SPRINT 12: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - none in this sprint
3. Commit the work (`git add -A` then `git commit -m "Sprint 12: ..."`).
4. Run `scripts/accept.sh 12` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-12`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 12`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- Detection keyed on page names or element ids.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 12` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- The fold planner (sprint 13).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-12.md.
We are doing sprint 12 only: "Unsupported-feature detector", in this folder, on branch work/sprint-12.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 12 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 12 as you go. You are finished only when its last line says
   "SPRINT 12: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, detect more unsupported CSS instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
