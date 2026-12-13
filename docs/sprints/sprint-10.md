# Sprint 10: Inline layout and text wrapping

| | |
|---|---|
| Phase | Phase 5: block and inline layout |
| Estimated time | 6–8 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprints 8 and 9 accepted, tagged (`sprint-8`, `sprint-9`) and merged into `main`; `scripts/start_sprint.sh 10` checks this |
| Can run in parallel with | sprint 12 |

## Goal

Heights of predictable elements on supported pages are within the success-criterion error targets (median <= 4 px, p95 <= 16 px) against the fixtures.

## Why it matters

Text is what makes heights hard: the same paragraph is 3 lines on a desktop and 9 on a phone.

## What it looks like when done

- `layout` handles inline content, line boxes, line-height and images with sizes.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-10-....txt
SPRINT 10: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R10.1** Implement inline formatting (line boxes, line-height, vertical metrics, inline-block with explicit size, replaced elements with known sizes).
- **R10.2** Images without a known size are `predictable: false` (`unknown-size`).
- **R10.3** Unskip and pass `tests/test_layout.py::test_inline_layout`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 10` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Height error on supported pages | predictable elements on every supported page vs fixtures, every bucket | median <= 4 px, p95 <= 16 px | S10.1 |
| 2 | Coverage on supported pages | share of rendered body elements on supported pages that are predictable | >= 90% in every bucket | S10.2 |
| 3 | Vertical position error on supported pages | \|predicted y - reference y\| of predictable elements, every bucket | median <= 4 px, p95 <= 16 px | S10.3 |
| 4 | Golden pages with inline content exact | golden pages requiring block and/or inline | max difference <= 0.01 px | S10.4 |
| 5 | Random text robustness | 30 generated pages of random text in the bundled font (seed from the commit) | 30 of 30 valid (zero-defect, seed from the commit) | S10.5 |
| 6 | Reference interpreter | sys.version_info of the runner and engine | 3.12 | C1 |
| 7 | Protected files unchanged | git: working tree vs. the newest annotated acceptance-vN tag (acceptance/protected.txt read from the tag) | 0 changes | C2 |
| 8 | No forbidden dependencies | AST import scan of src/foldline; pyproject dependency lists | 0 problems | C3 |
| 9 | Core imports with the standard library only | subprocess: python -I -S imports every core module, then checks sys.modules | 0 errors | C4 |
| 10 | foldline.js size | file size of src/foldline/static/foldline.js | < 2048 bytes | C5 |
| 11 | ruff | python -m ruff check . | 0 findings | C6 |
| 12 | pytest | python -m pytest (includes the acceptance self-tests) | exit 0 | C7 |
| 13 | No skipped tests for this or a prerequisite sprint | JUnit XML from C7: skip reasons must name a sprint that is neither this one nor one of its prerequisites (acceptance/sprintdeps.py) | 0 skips | C8 |
| 14 | Scaffold tests kept and enabled | acceptance/required_tests.txt against the JUnit XML from C7 | 0 problems | C9 |
| 15 | Work committed | git status --porcelain | clean | C10 |
| 16 | No regressions | every automated check of the prerequisite sprints 0, 1, 2, 3, 4, 5, 6, 7, 8 and 9 re-run (scaled down; the success criteria at full size); requires tags sprint-8, sprint-9 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 10`. The last line
   must say `SPRINT 10: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - none in this sprint
3. Commit the work (`git add -A` then `git commit -m "Sprint 10: ..."`).
4. Run `scripts/accept.sh 10` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-10`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 10`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- Errors lowered by excluding elements from 'predictable' without a real reason.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 10` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- Flexbox (sprint 11).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-10.md.
We are doing sprint 10 only: "Inline layout and text wrapping", in this folder, on branch work/sprint-10.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 10 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 10 as you go. You are finished only when its last line says
   "SPRINT 10: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, reduce p95 height error instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
