# Sprint 9: Block layout

| | |
|---|---|
| Phase | Phase 5: block and inline layout |
| Estimated time | 6–8 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprints 2, 6 and 7 accepted, tagged (`sprint-2`, `sprint-6`, `sprint-7`) and merged into `main`; `scripts/start_sprint.sh 9` checks this |
| Can run in parallel with | sprint 8 |

## Goal

Block layout is exact on the block-only golden pages and close to Chromium on block pages, within 5 s per page per bucket.

## Why it matters

Most of a page is blocks stacked on top of each other. This sprint predicts where each block sits and how tall it is.

## What it looks like when done

- `layout PAGE --bucket B` prints boxes, `predictable` and `reason` for every element.
- `scripts/try_page.sh PAGE 768x1024` shows predicted boxes over the reference.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-09-....txt
SPRINT 9: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R9.1** Implement block formatting (width, margins with collapsing, padding, borders, box-sizing, min/max sizes, auto heights) in `src/foldline/layout/`.
- **R9.2** Every element the engine cannot predict reliably is `predictable: false` with a reason.
- **R9.3** `src_start` for every element with a start tag.
- **R9.4** Unskip and pass `tests/test_layout.py::test_block_layout`.
- **R9.5** Layout time is recorded per page and bucket (S9.4).

## Metrics and targets

Every check below is run by `scripts/accept.sh 9` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Block layout exact on golden pages | 'layout' of golden pages that require only 'block' vs the hand-computed boxes | max difference <= 0.01 px | S9.1 |
| 2 | Block pages against Chromium | height error of predictable elements on 'block' pages vs fixtures, every bucket | median <= 1 px, p95 <= 4 px | S9.2 |
| 3 | Layout runs everywhere | 'layout' on every page and bucket; output validated (boxes, predictable, reasons) | 100% of page x bucket | S9.3 |
| 4 | Layout time per page per bucket | wall time of 'layout' (process start included), every page and bucket | max <= 5 s | S9.4 |
| 5 | Layout robustness | 30 mutated test pages (seed from the commit) through 'layout' | 30 of 30 (zero-defect, seed from the commit) | S9.5 |
| 6 | Coverage on block pages | share of rendered body elements on 'block' pages that are predictable | >= 90% in every bucket | S9.6 |
| 7 | Reference interpreter | sys.version_info of the runner and engine | 3.12 | C1 |
| 8 | Protected files unchanged | git: working tree vs. the newest annotated acceptance-vN tag (acceptance/protected.txt read from the tag) | 0 changes | C2 |
| 9 | No forbidden dependencies | AST import scan of src/foldline; pyproject dependency lists | 0 problems | C3 |
| 10 | Core imports with the standard library only | subprocess: python -I -S imports every core module, then checks sys.modules | 0 errors | C4 |
| 11 | foldline.js size | file size of src/foldline/static/foldline.js | < 2048 bytes | C5 |
| 12 | ruff | python -m ruff check . | 0 findings | C6 |
| 13 | pytest | python -m pytest (includes the acceptance self-tests) | exit 0 | C7 |
| 14 | No skipped tests for this or a prerequisite sprint | JUnit XML from C7: skip reasons must name a sprint that is neither this one nor one of its prerequisites (acceptance/sprintdeps.py) | 0 skips | C8 |
| 15 | Scaffold tests kept and enabled | acceptance/required_tests.txt against the JUnit XML from C7 | 0 problems | C9 |
| 16 | Work committed | git status --porcelain | clean | C10 |
| 17 | No regressions | every automated check of the prerequisite sprints 0, 1, 2, 3, 4, 5, 6 and 7 re-run (scaled down; the success criteria at full size); requires tags sprint-2, sprint-6, sprint-7 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 9`. The last line
   must say `SPRINT 9: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - none in this sprint
3. Commit the work (`git add -A` then `git commit -m "Sprint 9: ..."`).
4. Run `scripts/accept.sh 9` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-9`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 9`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- Elements marked predictable while their box is a guess.
- Coverage raised by marking everything predictable.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 9` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- Inline text layout (sprint 10).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-09.md.
We are doing sprint 9 only: "Block layout", in this folder, on branch work/sprint-9.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 9 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 9 as you go. You are finished only when its last line says
   "SPRINT 9: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, raise coverage on block pages (S9.6) instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
