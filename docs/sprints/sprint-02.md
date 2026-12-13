# Sprint 2: Harness II: shift, payload, golden pages and baseline

| | |
|---|---|
| Phase | Phase 1: reference harness |
| Estimated time | 4–5 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprint 1 accepted, tagged (`sprint-1`) and merged into `main`; `scripts/start_sprint.sh 2` checks this |
| Can run in parallel with | sprints 3, 4, 5, 6 and 7 |

## Goal

The harness also computes calculated CLS and payload bytes; at least 5 hand-computed golden pages exist; and a trivial baseline predictor's numbers are recorded.

## Why it matters

Golden pages are pages simple enough that the right answer can be worked out by hand, so layout bugs can be pinned down exactly. The baseline shows how a 'do nothing clever' engine scores, so later progress is visible.

## What it looks like when done

- `harness/shift.py`, `harness/payload.py` and `harness/baseline.py` work.
- `references/golden/*.json` has at least 5 pages, each box with a `why`.
- `docs/success-criteria.md` has `- RESULT baseline.fold_agreement.<bucket> <value>` lines
  under `## Results` (one per bucket).

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-02-....txt
SPRINT 2: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R2.1** Implement `harness/shift.py` (calculated CLS exactly as `docs/interfaces.md` section 6) and `harness/payload.py`.
- **R2.2** Implement `harness/baseline.py`: a plan per page and bucket that inlines everything.
- **R2.3** Write at least 5 golden expectations in `references/golden/` (3 block-only, 1 with inline text, 1 with flex), every box with a `why`; they must agree with the Chromium fixtures within 1 px.
- **R2.4** Record the runner's baseline fold agreement per bucket under `## Results` in `docs/success-criteria.md` (the human pastes the lines Claude Code proposes).
- **R2.5** Unskip and pass `tests/test_harness.py::test_calculated_cls`.
- **R2.6** After this sprint the human re-tags (acceptance-v3) to freeze `references/golden/`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 2` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Calculated CLS agrees with the runner | plans with planted placeholder errors; harness/shift.py vs the runner, every page/bucket | equal (1e-6) | S2.1 |
| 2 | Payload numbers agree with the runner | first responses of known length; harness/payload.py bytes, ratio and long-page flag | equal | S2.2 |
| 3 | Golden expectations complete | references/golden/*.json: >= 5 pages (>= 3 'block', >= 1 'inline', >= 1 'flex'), valid, a 'why' for every box, every rendered body element covered | all true | S2.3 |
| 4 | Golden expectations agree with Chromium | every hand-computed box vs the Chromium fixture of the same golden page | max difference <= 1.0 px | S2.4 |
| 5 | Baseline predictor | harness/baseline.py writes a plan per page and bucket; all valid; nothing deferred | 100% of page x bucket | S2.5 |
| 6 | Baseline numbers recorded | '- RESULT baseline.fold_agreement.<bucket> <value>' lines under ## Results in docs/success-criteria.md vs the runner's own numbers | equal (0.0005) | S2.6 |
| 7 | Golden pages look right | scripts/try_page.sh golden/<name> 768x1024 for 2 golden pages; open in Chrome | boxes match (manual) | M2.1 |
| 8 | Derivations make sense | Read the 'why' of 5 boxes in references/golden/*.json; ask Claude Code to explain one | plausible (manual) | M2.2 |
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
| 19 | No regressions | every automated check of the prerequisite sprints 0 and 1 re-run (scaled down; the success criteria at full size); requires tag sprint-1 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 2`. The last line
   must say `SPRINT 2: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - M2.1 Golden pages look right: scripts/try_page.sh golden/<name> 768x1024 for 2 golden pages; open in Chrome (target: boxes match)
   - M2.2 Derivations make sense: Read the 'why' of 5 boxes in references/golden/*.json; ask Claude Code to explain one (target: plausible)
3. Commit the work (`git add -A` then `git commit -m "Sprint 2: ..."`).
4. Run `scripts/accept.sh 2` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-2`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 2`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- A golden box copied from the fixture without a real derivation in `why`.
- Golden pages were changed after their fixtures were captured.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 2` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- Engine code.
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-02.md.
We are doing sprint 2 only: "Harness II: shift, payload, golden pages and baseline", in this folder, on branch work/sprint-2.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 2 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 2 as you go. You are finished only when its last line says
   "SPRINT 2: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, add more golden pages (inline text, nested blocks) instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
