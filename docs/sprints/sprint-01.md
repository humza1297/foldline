# Sprint 1: Harness I: load, validate and compare

| | |
|---|---|
| Phase | Phase 1: reference harness |
| Estimated time | 4–5 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprint 0 accepted, tagged (`sprint-0`) and merged into `main`; `scripts/start_sprint.sh 1` checks this |
| Can run in parallel with | sprints 3, 4, 5, 6 and 7 |

## Goal

The harness loads and validates every fixture, compares predicted boxes with the reference, and computes fold agreement and height error exactly as the runner does.

## Why it matters

The harness is the measuring tape for every later sprint. Before trusting it we prove it can spot mistakes we plant on purpose.

## What it looks like when done

- `harness/compare.py validate fixtures --json` prints `{"valid": true, ...}`.
- `harness/compare.py boxes` and `harness/compare.py fold` work on the formats in
  `docs/interfaces.md` section 7.
- `scripts/try_page.sh PAGE 360x800 --demo-planted` writes an overlay with 3 red boxes.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-01-....txt
SPRINT 1: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R1.1** Implement `harness/compare.py validate`, `boxes` and `fold` with the inputs, outputs and exit codes in `docs/interfaces.md` section 7.
- **R1.2** `validate` names the file and the element of every problem, and never crashes on malformed input (exit 1 with a message instead).
- **R1.3** `fold` computes fold agreement, false deferrals and height error (median, nearest-rank p95) with the definitions in `docs/interfaces.md` section 6.
- **R1.4** The harness imports nothing from `acceptance/` and nothing outside the standard library.
- **R1.5** Unskip and pass `tests/test_harness.py::test_fixture_validation`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 1` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Harness validates the real fixtures | python harness/compare.py validate fixtures --json; runner validates too | exit 0, valid | S1.1 |
| 2 | Planted fixture errors found | 3 corrupted copies of a fixture (missing height, duplicate id, negative width): validate must fail and name the right element; the clean copy must pass | 3 of 3 | S1.2 |
| 3 | Planted box errors found | layout copied from a fixture with height +7.25 px, y +3.5 px and one element removed: compare.py boxes must report exactly those 3, with the right size | 3 of 3, nothing else | S1.3 |
| 4 | Fold agreement agrees with the runner | plans built from the fixtures with planted wrong decisions; compare.py fold vs the runner's own computation, per bucket | equal (1e-9); same false deferrals | S1.4 |
| 5 | Height error agrees with the runner | placeholder heights with planted errors; compare.py fold median, p95 and n vs the runner | equal (1e-6) | S1.5 |
| 6 | Harness speed | compare.py fold over every page and bucket (wall time) | <= 60 s | S1.6 |
| 7 | Harness robustness on generated fixtures | 50 mutated fixtures (seed from the commit): validate never crashes and agrees with the runner's verdict on every file | 50 of 50 (zero-defect, seed from the commit) | S1.7 |
| 8 | Planted errors visible | scripts/try_page.sh PAGE 360x800 --demo-planted; open the file in Chrome | 3 red boxes (manual) | M1.1 |
| 9 | Reference interpreter | sys.version_info of the runner and engine | 3.12 | C1 |
| 10 | Protected files unchanged | git: working tree vs. the newest annotated acceptance-vN tag (acceptance/protected.txt read from the tag) | 0 changes | C2 |
| 11 | No forbidden dependencies | AST import scan of src/foldline; pyproject dependency lists | 0 problems | C3 |
| 12 | Core imports with the standard library only | subprocess: python -I -S imports every core module, then checks sys.modules | 0 errors | C4 |
| 13 | foldline.js size | file size of src/foldline/static/foldline.js | < 2048 bytes | C5 |
| 14 | ruff | python -m ruff check . | 0 findings | C6 |
| 15 | pytest | python -m pytest (includes the acceptance self-tests) | exit 0 | C7 |
| 16 | No skipped tests for this or a prerequisite sprint | JUnit XML from C7: skip reasons must name a sprint that is neither this one nor one of its prerequisites (acceptance/sprintdeps.py) | 0 skips | C8 |
| 17 | Scaffold tests kept and enabled | acceptance/required_tests.txt against the JUnit XML from C7 | 0 problems | C9 |
| 18 | Work committed | git status --porcelain | clean | C10 |
| 19 | No regressions | every automated check of the prerequisite sprints 0 re-run (scaled down; the success criteria at full size); requires tag sprint-0 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 1`. The last line
   must say `SPRINT 1: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - M1.1 Planted errors visible: scripts/try_page.sh PAGE 360x800 --demo-planted; open the file in Chrome (target: 3 red boxes)
3. Commit the work (`git add -A` then `git commit -m "Sprint 1: ..."`).
4. Run `scripts/accept.sh 1` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-1`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 1`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- The harness copies code from `acceptance/` instead of implementing the definitions.
- Planted errors are found only because the planted values were special-cased.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 1` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- Calculated CLS, payload bytes and golden pages (sprint 2).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-01.md.
We are doing sprint 1 only: "Harness I: load, validate and compare", in this folder, on branch work/sprint-1.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 1 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 1 as you go. You are finished only when its last line says
   "SPRINT 1: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, add more unit tests for malformed fixtures instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
