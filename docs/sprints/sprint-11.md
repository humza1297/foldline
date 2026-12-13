# Sprint 11: Flexbox subset

| | |
|---|---|
| Phase | Phase 6: flexbox subset and unsupported-feature detector |
| Estimated time | 5–7 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprint 10 accepted, tagged (`sprint-10`) and merged into `main`; `scripts/start_sprint.sh 11` checks this |
| Can run in parallel with | sprint 12 |

## Goal

A documented subset of flexbox (rows and columns, grow, shrink, basis, wrap, justify and align) is laid out within the error targets on flex pages.

## Why it matters

Navigation bars, card rows and headers use flexbox. Without it many pages would be refused.

## What it looks like when done

- Flex containers in the subset are laid out; anything outside it is unpredictable.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-11-....txt
SPRINT 11: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R11.1** Implement the flex subset in `src/foldline/layout/flex.py` and document the subset in `docs/design.md`.
- **R11.2** Features outside the subset make the container `predictable: false`.
- **R11.3** Unskip and pass `tests/test_layout.py::test_flex_layout`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 11` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Flex pages: height error | predictable elements on 'flex' pages vs fixtures, every bucket | median <= 4 px, p95 <= 16 px | S11.1 |
| 2 | Flex pages: x and width error | max(\|x error\|, \|width error\|) of predictable elements on 'flex' pages | median <= 4 px, p95 <= 16 px | S11.2 |
| 3 | Coverage on flex pages | predictable share on 'flex' pages | >= 90% in every bucket | S11.3 |
| 4 | All golden pages exact | every golden page, every bucket | max difference <= 0.01 px | S11.4 |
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
| 15 | No regressions | every automated check of the prerequisite sprints 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 and 10 re-run (scaled down; the success criteria at full size); requires tag sprint-10 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 11`. The last line
   must say `SPRINT 11: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - none in this sprint
3. Commit the work (`git add -A` then `git commit -m "Sprint 11: ..."`).
4. Run `scripts/accept.sh 11` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-11`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 11`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- Golden flex expectations changed (they are frozen).
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 11` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- Grid (never supported: always refused).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-11.md.
We are doing sprint 11 only: "Flexbox subset", in this folder, on branch work/sprint-11.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 11 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 11 as you go. You are finished only when its last line says
   "SPRINT 11: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, cover more flex properties instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
