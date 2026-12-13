# Sprint 18: Full benchmark

| | |
|---|---|
| Phase | Phase 9: adapters, images, benchmark, wheel |
| Estimated time | 5–8 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprints 16 and 17 accepted, tagged (`sprint-16`, `sprint-17`) and merged into `main`; `scripts/start_sprint.sh 18` checks this |
| Can run in parallel with | none: every other sprint comes before or after it |

## Goal

Every success criterion is measured on every page and bucket, the harness benchmark agrees with the runner, and the final scorecard is recorded.

## Why it matters

This is the proof the project does what it promises, on the whole test set.

## What it looks like when done

- `python harness/benchmark.py --out harness/results/bench --json` prints the scorecard.
- `## Results` in `docs/success-criteria.md` has the `- RESULT final.*` lines.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-18-....txt
SPRINT 18: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R18.1** Implement `harness/benchmark.py` (section 7 of the interfaces).
- **R18.2** Fix whatever stops any criterion from passing on the full set.
- **R18.3** Record the scorecard under `## Results`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 18` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Success criterion 1: fold agreement | as S13.1, every page | >= 95% in every bucket | S18.1 |
| 2 | Success criterion 2: zero false deferrals | as S13.2, every page | 0 (zero-defect, seed from the commit) | S18.2 |
| 3 | Success criterion 3: placeholder height error | as S13.3, every page | median <= 4 px, p95 <= 16 px | S18.3 |
| 4 | Success criterion 4: calculated CLS | as S13.4, every page | <= 0.01 for every page in every bucket | S18.4 |
| 5 | Success criterion 5: payload | as S14.1 plus S14.2, every page | <= 0.40 on long pages; 0 above-fold elements missing | S18.5 |
| 6 | Benchmark agrees with the runner | python harness/benchmark.py --json vs the runner's scorecard | equal (1e-6) | S18.6 |
| 7 | Scorecard recorded | '- RESULT final.<name> <value>' lines under ## Results in docs/success-criteria.md vs the runner | equal (0.0005) | S18.7 |
| 8 | Every page measured | pages evaluated by the criteria = pages in the manifest (none dropped) | all | S18.8 |
| 9 | End-to-end time (information) | plan wall time over all pages and buckets | reported | S18.9 |
| 10 | Reference interpreter | sys.version_info of the runner and engine | 3.12 | C1 |
| 11 | Protected files unchanged | git: working tree vs. the newest annotated acceptance-vN tag (acceptance/protected.txt read from the tag) | 0 changes | C2 |
| 12 | No forbidden dependencies | AST import scan of src/foldline; pyproject dependency lists | 0 problems | C3 |
| 13 | Core imports with the standard library only | subprocess: python -I -S imports every core module, then checks sys.modules | 0 errors | C4 |
| 14 | foldline.js size | file size of src/foldline/static/foldline.js | < 2048 bytes | C5 |
| 15 | ruff | python -m ruff check . | 0 findings | C6 |
| 16 | pytest | python -m pytest (includes the acceptance self-tests) | exit 0 | C7 |
| 17 | No skipped tests for this or a prerequisite sprint | JUnit XML from C7: skip reasons must name a sprint that is neither this one nor one of its prerequisites (acceptance/sprintdeps.py) | 0 skips | C8 |
| 18 | Scaffold tests kept and enabled | acceptance/required_tests.txt against the JUnit XML from C7 | 0 problems | C9 |
| 19 | Work committed | git status --porcelain | clean | C10 |
| 20 | No regressions | every automated check of the prerequisite sprints 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 and 17 re-run (scaled down; the success criteria at full size); requires tags sprint-16, sprint-17 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 18`. The last line
   must say `SPRINT 18: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - none in this sprint
3. Commit the work (`git add -A` then `git commit -m "Sprint 18: ..."`).
4. Run `scripts/accept.sh 18` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-18`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 18`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- Pages dropped from the manifest (S18.8).
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 18` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- Packaging (sprint 19).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-18.md.
We are doing sprint 18 only: "Full benchmark", in this folder, on branch work/sprint-18.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 18 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 18 as you go. You are finished only when its last line says
   "SPRINT 18: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, improve the weakest criterion further instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
