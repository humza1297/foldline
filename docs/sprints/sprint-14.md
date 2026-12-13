# Sprint 14: Streaming, deferred fragments and foldline.js

| | |
|---|---|
| Phase | Phase 7: fold planner, placeholders and streaming |
| Estimated time | 5–6 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprint 13 accepted, tagged (`sprint-13`) and merged into `main`; `scripts/start_sprint.sh 14` checks this |
| Can run in parallel with | sprint 15 |

## Goal

The engine produces a first response, fragments and a stream that rebuild the page byte for byte, with the loader under 2 KB, meeting the payload criterion.

## Why it matters

This is what the visitor's browser receives first. It must be small, contain everything visible, and reserve space for the rest.

## What it looks like when done

- `first-response`, `fragments` and `stream` work; `scripts/try_stream.sh PAGE 360x800`
  serves the result locally for Chrome.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-14-....txt
SPRINT 14: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R14.1** Implement `src/foldline/fold/stream.py` exactly as `docs/interfaces.md` defines.
- **R14.2** Write `src/foldline/static/foldline.js` (vanilla JS, IntersectionObserver, under 2048 bytes) that fetches `<data-base><id>` or uses `<template data-foldline-fragment>`.
- **R14.3** Unskip and pass `tests/test_fold.py::test_streaming`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 14` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Payload ratio (success criterion 5) | first-response bytes / page bytes at 360x800, every long page (>= 2 viewports tall) | <= 0.40 for every long page | S14.1 |
| 2 | Above-the-fold content is in the first response | every element above the fold in the reference: inline in the plan, its src_start points at its start tag, and that offset is outside every removed range | 0 violations (zero-defect, seed from the commit) | S14.2 |
| 3 | First response + fragments = original page | the runner's own reassembly (docs/interfaces.md) must give back the page byte for byte | 100% of page x bucket | S14.3 |
| 4 | Streamed chunks | 'stream': chunk 1 + last chunk = first response; middle chunks are <template data-foldline-fragment> wrappers of each fragment, in order | 100% of page x bucket | S14.4 |
| 5 | Placeholder heights in the first response | the style block reserves exactly each plan placeholder height | 100% of placeholders | S14.5 |
| 6 | Loader script | src/foldline/static/foldline.js uses IntersectionObserver and reads data-foldline / data-base | all present | S14.6 |
| 7 | Harness payload agrees on engine output | harness/payload.py on the engine's first responses vs the runner | equal | S14.7 |
| 8 | No visible jump | scripts/try_stream.sh PAGE 360x800; open the printed address in Chrome (DevTools device toolbar 360x800); scroll slowly to the end | content appears without anything jumping (manual) | M14.1 |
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
| 19 | No regressions | every automated check of the prerequisite sprints 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12 and 13 re-run (scaled down; the success criteria at full size); requires tag sprint-13 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 14`. The last line
   must say `SPRINT 14: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - M14.1 No visible jump: scripts/try_stream.sh PAGE 360x800; open the printed address in Chrome (DevTools device toolbar 360x800); scroll slowly to the end (target: content appears without anything jumping)
3. Commit the work (`git add -A` then `git commit -m "Sprint 14: ..."`).
4. Run `scripts/accept.sh 14` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-14`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 14`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- The first response altered in any way the interface does not list.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 14` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- The cache (sprint 15) and adapters (sprints 16-17).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-14.md.
We are doing sprint 14 only: "Streaming, deferred fragments and foldline.js", in this folder, on branch work/sprint-14.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 14 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 14 as you go. You are finished only when its last line says
   "SPRINT 14: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, lower the worst payload ratio instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
