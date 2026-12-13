# Sprint 13: Fold planner and exact-height placeholders

| | |
|---|---|
| Phase | Phase 7: fold planner, placeholders and streaming |
| Estimated time | 5–7 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprints 11 and 12 accepted, tagged (`sprint-11`, `sprint-12`) and merged into `main`; `scripts/start_sprint.sh 13` checks this |
| Can run in parallel with | none: every other sprint comes before or after it |

## Goal

The planner decides inline, defer or never-defer per element and bucket, and meets the fold-agreement, zero-false-deferral, placeholder-height and CLS success criteria.

## Why it matters

This is the product: deciding what can wait, and reserving exactly the right space so nothing jumps when it arrives.

## What it looks like when done

- `plan PAGE --bucket B` prints the plan; `scripts/try_plan.sh PAGE 360x800` shows the
  fold line and deferred parts.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-13-....txt
SPRINT 13: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R13.1** Implement `src/foldline/fold/planner.py` and `placeholders.py` with the refuse-to-defer rule: defer only predictable subtrees whose predicted top is at or below the cut.
- **R13.2** Placeholder heights are the predicted border-box heights.
- **R13.3** Unskip and pass `tests/test_fold.py::test_fold_planner`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 13` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Fold agreement (success criterion 1) | share of rendered body elements whose inline/defer decision matches the reference, pooled over all pages, per bucket | >= 95% in every bucket | S13.1 |
| 2 | False deferrals (success criterion 2) | elements deferred (or missing) but above the fold in the reference, all pages and buckets | 0 (zero-defect, seed from the commit) | S13.2 |
| 3 | Placeholder height error (success criterion 3) | \|placeholder height - reference height\| over all placeholder roots, all pages and buckets | median <= 4 px, p95 <= 16 px | S13.3 |
| 4 | Calculated CLS (success criterion 4) | runner's calculated CLS per page and bucket (docs/interfaces.md) | <= 0.01 for every page in every bucket | S13.4 |
| 5 | Never defer the unpredictable | placeholder roots and their descendants are predictable=true in 'layout' | 0 violations (zero-defect, seed from the commit) | S13.5 |
| 6 | Plans are well-formed | every plan validated: decisions, placeholder roots, deferred subtrees | 100% of page x bucket | S13.6 |
| 7 | Harness agrees on the engine's plans | harness/compare.py fold and harness/shift.py on the engine's plans vs the runner | equal (1e-6) | S13.7 |
| 8 | Plan time per page per bucket | wall time of 'plan', every page and bucket | max <= 5 s | S13.8 |
| 9 | Planner robustness | 30 mutated pages (seed from the commit) through 'plan'; output well-formed | 30 of 30 (zero-defect, seed from the commit) | S13.9 |
| 10 | Fold line looks right | scripts/try_plan.sh PAGE 360x800 for 3 pages; open in Chrome | deferred parts are below the line (manual) | M13.1 |
| 11 | Reference interpreter | sys.version_info of the runner and engine | 3.12 | C1 |
| 12 | Protected files unchanged | git: working tree vs. the newest annotated acceptance-vN tag (acceptance/protected.txt read from the tag) | 0 changes | C2 |
| 13 | No forbidden dependencies | AST import scan of src/foldline; pyproject dependency lists | 0 problems | C3 |
| 14 | Core imports with the standard library only | subprocess: python -I -S imports every core module, then checks sys.modules | 0 errors | C4 |
| 15 | foldline.js size | file size of src/foldline/static/foldline.js | < 2048 bytes | C5 |
| 16 | ruff | python -m ruff check . | 0 findings | C6 |
| 17 | pytest | python -m pytest (includes the acceptance self-tests) | exit 0 | C7 |
| 18 | No skipped tests for this or a prerequisite sprint | JUnit XML from C7: skip reasons must name a sprint that is neither this one nor one of its prerequisites (acceptance/sprintdeps.py) | 0 skips | C8 |
| 19 | Scaffold tests kept and enabled | acceptance/required_tests.txt against the JUnit XML from C7 | 0 problems | C9 |
| 20 | Work committed | git status --porcelain | clean | C10 |
| 21 | No regressions | every automated check of the prerequisite sprints 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11 and 12 re-run (scaled down; the success criteria at full size); requires tags sprint-11, sprint-12 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 13`. The last line
   must say `SPRINT 13: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - M13.1 Fold line looks right: scripts/try_plan.sh PAGE 360x800 for 3 pages; open in Chrome (target: deferred parts are below the line)
3. Commit the work (`git add -A` then `git commit -m "Sprint 13: ..."`).
4. Run `scripts/accept.sh 13` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-13`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 13`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- False deferrals avoided by deferring nothing (fold agreement would fail).
- An ACCEPT-METRIC line for S13.2 (the runner refuses it).
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 13` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- Producing the first response (sprint 14).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-13.md.
We are doing sprint 13 only: "Fold planner and exact-height placeholders", in this folder, on branch work/sprint-13.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 13 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 13 as you go. You are finished only when its last line says
   "SPRINT 13: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, raise fold agreement in the weakest bucket instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
