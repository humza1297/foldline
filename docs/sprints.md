# Sprints (protected)

The work is split into 20 sprints. A sprint is one block of work with Claude Code of at least
3 hours that delivers exactly **one milestone** you can verify without reading code.

## Who does what

- **You (the human)** choose when a sprint starts, paste its prompt, approve the plan, run the
  acceptance runner in your own terminal, do the manual checks, commit, and tag. You own
  `docs/decisions.md` and the tags. You never need to read or write code.
- **Claude Code** plans in plain language, writes all code and tests, runs the runner while it
  works, and reports with the runner's output. It works only on the sprint it was given and never
  edits protected files (`acceptance/protected.txt`).
- **The acceptance runner** (`scripts/accept.sh N`) decides whether the automated part of a
  sprint is done. It was written before any engine code and measures against frozen, independent
  references (see `acceptance/README.md`).

## Checks run in every sprint

| Check | What | How | Target |
|---|---|---|---|
| C1 | Reference interpreter | sys.version_info of the runner and engine | 3.12 |
| C2 | Protected files unchanged | git: working tree vs. the newest annotated acceptance-vN tag (acceptance/protected.txt read from the tag) | 0 changes |
| C3 | No forbidden dependencies | AST import scan of src/foldline; pyproject dependency lists | 0 problems |
| C4 | Core imports with the standard library only | subprocess: python -I -S imports every core module, then checks sys.modules | 0 errors |
| C5 | foldline.js size | file size of src/foldline/static/foldline.js | < 2048 bytes |
| C6 | ruff | python -m ruff check . | 0 findings |
| C7 | pytest | python -m pytest (includes the acceptance self-tests) | exit 0 |
| C8 | No skipped tests for this or a prerequisite sprint | JUnit XML from C7: skip reasons must name a sprint that is neither this one nor one of its prerequisites (acceptance/sprintdeps.py) | 0 skips |
| C9 | Scaffold tests kept and enabled | acceptance/required_tests.txt against the JUnit XML from C7 | 0 problems |
| C10 | Work committed | git status --porcelain | clean |
| REG | No regressions | every prerequisite sprint's automated checks, re-run quickly (the success criteria at full size); the direct prerequisites must be tagged and merged | all PASS |

## Overview

| Sprint | Milestone | Needs | Can run in parallel with | Est. hours | Page |
|---|---|---|---|---|---|
| 0 | Test pages, capture script and frozen fixtures (online) | — | — | 4–6 | [sprint-00.md](sprints/sprint-00.md) |
| 1 | Harness I: load, validate and compare | 0 | 3, 4, 5, 6, 7 | 4–5 | [sprint-01.md](sprints/sprint-01.md) |
| 2 | Harness II: shift, payload, golden pages and baseline | 1 | 3, 4, 5, 6, 7 | 4–5 | [sprint-02.md](sprints/sprint-02.md) |
| 3 | HTML tokenizer | 0 | 1, 2, 7, 8 | 5–7 | [sprint-03.md](sprints/sprint-03.md) |
| 4 | HTML tree builder | 3 | 1, 2, 7, 8 | 5–7 | [sprint-04.md](sprints/sprint-04.md) |
| 5 | CSS parser and selectors | 4 | 1, 2, 7, 8 | 5–6 | [sprint-05.md](sprints/sprint-05.md) |
| 6 | Cascade, inheritance, computed values and media queries | 5 | 1, 2, 7, 8 | 5–7 | [sprint-06.md](sprints/sprint-06.md) |
| 7 | Font reader | 0 | 1, 2, 3, 4, 5, 6 | 4–6 | [sprint-07.md](sprints/sprint-07.md) |
| 8 | Line breaking | 2, 7 | 3, 4, 5, 6, 9, 12 | 5–7 | [sprint-08.md](sprints/sprint-08.md) |
| 9 | Block layout | 2, 6, 7 | 8 | 6–8 | [sprint-09.md](sprints/sprint-09.md) |
| 10 | Inline layout and text wrapping | 8, 9 | 12 | 6–8 | [sprint-10.md](sprints/sprint-10.md) |
| 11 | Flexbox subset | 10 | 12 | 5–7 | [sprint-11.md](sprints/sprint-11.md) |
| 12 | Unsupported-feature detector | 9 | 8, 10, 11 | 3–5 | [sprint-12.md](sprints/sprint-12.md) |
| 13 | Fold planner and exact-height placeholders | 11, 12 | — | 5–7 | [sprint-13.md](sprints/sprint-13.md) |
| 14 | Streaming, deferred fragments and foldline.js | 13 | 15 | 5–6 | [sprint-14.md](sprints/sprint-14.md) |
| 15 | Dependency-aware cache with exact invalidation | 13 | 14 | 4–6 | [sprint-15.md](sprints/sprint-15.md) |
| 16 | Django adapter and demo | 14, 15 | 17 | 4–5 | [sprint-16.md](sprints/sprint-16.md) |
| 17 | Flask adapter, demo and image variants | 14, 15 | 16 | 4–5 | [sprint-17.md](sprints/sprint-17.md) |
| 18 | Full benchmark | 16, 17 | — | 5–8 | [sprint-18.md](sprints/sprint-18.md) |
| 19 | Offline wheel build, docs and final scorecard | 18 | — | 3–4 | [sprint-19.md](sprints/sprint-19.md) |
| | **Total work** | | | **91–125** | |

"Needs" lists the sprints that must be accepted, tagged and merged into `main` first; their own
prerequisites follow. The estimates are Claude Code working time per sprint; your own time
(reading the plan, running the runner, the manual checks) comes on top.

## Order and parallel tracks

Sprints are not strictly one after another. The table above, kept in
`acceptance/sprintdeps.py`, is what the runner enforces: a sprint can be accepted once the
sprints it needs are accepted, tagged and merged, and its regression check re-runs exactly
those sprints.

After Sprint 0 three tracks are independent and can run at the same time, each in its own
folder and branch:

- **Track A (harness):** sprints 1 → 2
- **Track B (HTML and CSS):** sprints 3 → 4 → 5 → 6
- **Track C (fonts and text):** sprints 7 → 8

They join at sprint 9 (block layout), which needs 2, 6 and 7. Later, 12 can run alongside 10
and 11, 15 alongside 14, and 16 alongside 17. Sprints 13, 18 and 19 wait for everything before
them.

The longest chain is sprints 0 → 3 → 4 → 5 → 6 → 9 → 10 → 11 → 13 → 14 → 16 → 18 → 19: about **63–86 hours**. That
is the shortest possible elapsed time if every parallel sprint runs at the same time, against
91–125 hours of total work. Running sprints in parallel means more to review at once;
running them one at a time, in number order, always works too.

How to start, run and finish parallel sprints (folders, branches, merging) is in
`docs/workflow.md`.

## Finishing early

A sprint that finishes early **widens its own coverage** (each sprint page says how); it never
starts another sprint. One milestone per sprint keeps every acceptance meaningful.

## The two kinds of human decisions

1. **Accepting a sprint.** Only you declare a sprint done: the runner's last line says
   `SPRINT N: AUTOMATED CHECKS ACCEPTED` in your terminal, the manual checks look right, you
   commit, re-run, and `git tag sprint-N`.
2. **Changing the rules.** Only you change a protected file or accept a measured value below a
   target, by typing a line in `docs/decisions.md` in one of the formats in
   `docs/interfaces.md` section 9 (`ACCEPT-METRIC` or `RETAG`). Claude Code may propose such a
   line and must explain it in plain words with an example; it never writes it.

## Sprint 0 runs online

Sprint 0 runs on an internet-connected machine before the offline sprints: the test pages are
collected, the capture script is implemented, and the Chromium fixtures are captured with the
bundled font, committed, and frozen with tag `acceptance-v2` (recorded in
`docs/decisions.md`). After sprint 2 the golden references are frozen the same way
(`acceptance-v3`). The offline desktop also has Chrome and Playwright, so re-capturing there is
technically possible, but only as a step you run on purpose; tests and the runner never launch
a browser.
