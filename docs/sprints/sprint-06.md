# Sprint 6: Cascade, inheritance, computed values and media queries

| | |
|---|---|
| Phase | Phase 3: CSS parser, cascade and media queries |
| Estimated time | 5–7 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprint 5 accepted, tagged (`sprint-5`) and merged into `main`; `scripts/start_sprint.sh 6` checks this |
| Can run in parallel with | sprints 1, 2, 7 and 8 |

## Goal

Computed styles agree with Chromium for 99% of values in every bucket, and media queries evaluate exactly per bucket.

## Why it matters

Layout needs each element's final styles. Media queries are why the same page looks different on a phone and a desktop.

## What it looks like when done

- `style PAGE --bucket B` prints computed styles; `media-batch` works.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-06-....txt
SPRINT 6: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R6.1** Implement the cascade (origin, specificity, order, `!important`, inline styles), inheritance, initial values and computed values for the 34 cascade properties.
- **R6.2** Implement media query evaluation in the capture's media environment.
- **R6.3** Unskip and pass `tests/test_css.py::test_cascade_and_media`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 6` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Computed styles agree with Chromium | 'style PAGE --bucket' vs fixture styles for 34 cascade properties, rendered elements, every page except js-dom | >= 99.0% of values in every bucket | S6.1 |
| 2 | Media queries per bucket | acceptance/data/media.json (hand-written) via media-batch | 100% of queries | S6.2 |
| 3 | Styles for every element | the style output lists every fixture element, every page except js-dom, every bucket | 100% of page x bucket | S6.3 |
| 4 | Style robustness | 30 mutated test pages (seed from the commit) through 'style' | 30 of 30 (exit 0 or 3) (zero-defect, seed from the commit) | S6.4 |
| 5 | Style time (information) | wall time of 'style' per page and bucket | reported | S6.5 |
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
| 16 | No regressions | every automated check of the prerequisite sprints 0, 3, 4 and 5 re-run (scaled down; the success criteria at full size); requires tag sprint-5 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 6`. The last line
   must say `SPRINT 6: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - none in this sprint
3. Commit the work (`git add -A` then `git commit -m "Sprint 6: ..."`).
4. Run `scripts/accept.sh 6` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-6`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 6`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- Values special-cased per page.
- Properties dropped from the comparison.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 6` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- Layout (sprint 9).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-06.md.
We are doing sprint 6 only: "Cascade, inheritance, computed values and media queries", in this folder, on branch work/sprint-6.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 6 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 6 as you go. You are finished only when its last line says
   "SPRINT 6: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, improve the lowest-scoring properties in S6.1 instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
