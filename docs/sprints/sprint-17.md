# Sprint 17: Flask adapter, demo and image variants

| | |
|---|---|
| Phase | Phase 9: adapters, images, benchmark, wheel |
| Estimated time | 4–5 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprints 14 and 15 accepted, tagged (`sprint-14`, `sprint-15`) and merged into `main`; `scripts/start_sprint.sh 17` checks this |
| Can run in parallel with | sprint 16 |

## Goal

The Flask extension behaves exactly like the Django middleware, and image variants are produced with Pillow (and refused cleanly without it).

## Why it matters

Flask sites get the same behaviour; image variants keep images small on phones.

## What it looks like when done

- `python examples/flask_demo/app.py` runs; `image-variants` works.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-17-....txt
SPRINT 17: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R17.1** Implement `src/foldline/adapters/flask/extension.py` and `src/foldline/images/`.
- **R17.2** Unskip and pass `tests/test_adapters.py::test_flask_extension` and `tests/test_adapters.py::test_image_variants`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 17` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Extras installed | flask and PIL importable by the runner's interpreter | yes | S17.1 |
| 2 | Flask: identical first response | extension response vs the engine's first-response | 100% of responses | S17.2 |
| 3 | Flask: fragments served exactly | as S16.3 | 100% of fragments | S17.3 |
| 4 | Flask: pass-through | as S16.4 | 3 of 3 | S17.4 |
| 5 | Image variants | image-variants on 3 generated images (widths 360, 768, 1440): exact widths, heights within 1 px of the aspect ratio, no upscaling, files readable by Pillow | 100% of files | S17.5 |
| 6 | Images without Pillow | image-variants with site-packages disabled (python -S) exits 3 (unsupported) | exit 3 | S17.6 |
| 7 | Flask demo in Chrome | Run examples/flask_demo/app.py, open it in Chrome, scroll to the end | page complete, nothing jumps (manual) | M17.1 |
| 8 | Reference interpreter | sys.version_info of the runner and engine | 3.12 | C1 |
| 9 | Protected files unchanged | git: working tree vs. the newest annotated acceptance-vN tag (acceptance/protected.txt read from the tag) | 0 changes | C2 |
| 10 | No forbidden dependencies | AST import scan of src/foldline; pyproject dependency lists | 0 problems | C3 |
| 11 | Core imports with the standard library only | subprocess: python -I -S imports every core module, then checks sys.modules | 0 errors | C4 |
| 12 | foldline.js size | file size of src/foldline/static/foldline.js | < 2048 bytes | C5 |
| 13 | ruff | python -m ruff check . | 0 findings | C6 |
| 14 | pytest | python -m pytest (includes the acceptance self-tests) | exit 0 | C7 |
| 15 | No skipped tests for this or a prerequisite sprint | JUnit XML from C7: skip reasons must name a sprint that is neither this one nor one of its prerequisites (acceptance/sprintdeps.py) | 0 skips | C8 |
| 16 | Scaffold tests kept and enabled | acceptance/required_tests.txt against the JUnit XML from C7 | 0 problems | C9 |
| 17 | Work committed | git status --porcelain | clean | C10 |
| 18 | No regressions | every automated check of the prerequisite sprints 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14 and 15 re-run (scaled down; the success criteria at full size); requires tags sprint-14, sprint-15 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 17`. The last line
   must say `SPRINT 17: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - M17.1 Flask demo in Chrome: Run examples/flask_demo/app.py, open it in Chrome, scroll to the end (target: page complete, nothing jumps)
3. Commit the work (`git add -A` then `git commit -m "Sprint 17: ..."`).
4. Run `scripts/accept.sh 17` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-17`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 17`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- Pillow imported by the core outside `images/`.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 17` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- The benchmark (sprint 18).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-17.md.
We are doing sprint 17 only: "Flask adapter, demo and image variants", in this folder, on branch work/sprint-17.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 17 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 17 as you go. You are finished only when its last line says
   "SPRINT 17: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, add more image formats instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
