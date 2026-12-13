# Sprint 15: Dependency-aware cache with exact invalidation

| | |
|---|---|
| Phase | Phase 8: dependency-aware cache |
| Estimated time | 4–6 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprint 13 accepted, tagged (`sprint-13`) and merged into `main`; `scripts/start_sprint.sh 15` checks this |
| Can run in parallel with | sprint 14 |

## Goal

Plans are cached with their exact dependencies (page, stylesheets, fonts), and a change to any dependency invalidates exactly the entries that use it.

## Why it matters

Layout analysis is too slow to run on every request. The cache must be fast and must never serve a stale plan.

## What it looks like when done

- `cache-plan`, `cache-list` and `cache-check` work.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-15-....txt
SPRINT 15: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R15.1** Implement `src/foldline/cache/` (deps, store, invalidate) with content hashes.
- **R15.2** A hit returns exactly the plan a cold run would produce.
- **R15.3** Unskip and pass `tests/test_cache.py::test_invalidation`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 15` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Dependencies are complete | cache-plan deps vs the runner's own scan: the page, every linked/imported stylesheet, and a font for every page with text | 100% of entries | S15.1 |
| 2 | Exact invalidation | in a temporary copy: change a stylesheet, a page and a font in turn; cache-check must report exactly the entries that depend on the changed file | 3 of 3 exact (zero-defect, seed from the commit) | S15.2 |
| 3 | Hits and misses | first cache-plan is a miss, the second a hit, with the same plan | 100% of entries | S15.3 |
| 4 | Cached plans equal fresh plans | cache-plan output (cache field removed) vs a cold 'plan' run | 100% of entries | S15.4 |
| 5 | Cache hits are fast | median wall time of a hit vs a miss (process start included) | hit <= 50% of miss | S15.5 |
| 6 | Never serve a stale plan | 50 random edits to stylesheets and pages in a copy (seed from the commit); after each, every cache-plan equals a cold plan | 50 of 50 (zero-defect, seed from the commit) | S15.6 |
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
| 17 | No regressions | every automated check of the prerequisite sprints 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12 and 13 re-run (scaled down; the success criteria at full size); requires tag sprint-13 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 15`. The last line
   must say `SPRINT 15: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - none in this sprint
3. Commit the work (`git add -A` then `git commit -m "Sprint 15: ..."`).
4. Run `scripts/accept.sh 15` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-15`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 15`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- Invalidation by clearing the whole cache (S15.2 needs exact sets).
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 15` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- Adapters (sprints 16-17).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-15.md.
We are doing sprint 15 only: "Dependency-aware cache with exact invalidation", in this folder, on branch work/sprint-15.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 15 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 15 as you go. You are finished only when its last line says
   "SPRINT 15: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, add cache size limits instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
