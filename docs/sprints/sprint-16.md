# Sprint 16: Django adapter and demo

| | |
|---|---|
| Phase | Phase 9: adapters, images, benchmark, wheel |
| Estimated time | 4–5 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprints 14 and 15 accepted, tagged (`sprint-14`, `sprint-15`) and merged into `main`; `scripts/start_sprint.sh 16` checks this |
| Can run in parallel with | sprint 17 |

## Goal

The Django middleware serves exactly the engine's first response and fragments, leaves other responses alone, and the demo runs.

## Why it matters

This is how a Django site uses foldline without changing its views.

## What it looks like when done

- `examples/django_demo` runs (`python examples/django_demo/manage.py runserver`).

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-16-....txt
SPRINT 16: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R16.1** Implement `src/foldline/adapters/django/` as `docs/interfaces.md` section 8 defines.
- **R16.2** Install the extras first: `scripts/setup_offline.sh --extras`.
- **R16.3** Unskip and pass `tests/test_adapters.py::test_django_middleware`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 16` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Extras installed | django importable by the runner's interpreter | yes | S16.1 |
| 2 | Django: identical first response | middleware response (header X-Foldline-Bucket) vs the engine's first-response with the same fragment base and loader src | 100% of responses | S16.2 |
| 3 | Django: fragments served exactly | GET <data-base><fragment id> returns the engine's fragment bytes | 100% of fragments | S16.3 |
| 4 | Django: pass-through | JSON responses, streaming responses and X-Foldline: off are not changed | 3 of 3 | S16.4 |
| 5 | Django demo | python examples/django_demo/manage.py check | exit 0 | S16.5 |
| 6 | Django demo in Chrome | Run the demo (examples/django_demo/README.md), open it in Chrome, scroll to the end | page complete, nothing jumps (manual) | M16.1 |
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
| 17 | No regressions | every automated check of the prerequisite sprints 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14 and 15 re-run (scaled down; the success criteria at full size); requires tags sprint-14, sprint-15 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 16`. The last line
   must say `SPRINT 16: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - M16.1 Django demo in Chrome: Run the demo (examples/django_demo/README.md), open it in Chrome, scroll to the end (target: page complete, nothing jumps)
3. Commit the work (`git add -A` then `git commit -m "Sprint 16: ..."`).
4. Run `scripts/accept.sh 16` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-16`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 16`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- The engine imports django anywhere outside `adapters/django`.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 16` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- Flask (sprint 17).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-16.md.
We are doing sprint 16 only: "Django adapter and demo", in this folder, on branch work/sprint-16.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 16 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 16 as you go. You are finished only when its last line says
   "SPRINT 16: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, add template-tag tests instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
