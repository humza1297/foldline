# Sprint 8: Line breaking

| | |
|---|---|
| Phase | Phase 4: font reader and line breaking |
| Estimated time | 5–7 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprints 2 and 7 accepted, tagged (`sprint-2`, `sprint-7`) and merged into `main`; `scripts/start_sprint.sh 8` checks this |
| Can run in parallel with | sprints 3, 4, 5, 6, 9 and 12 |

## Goal

Break opportunities pass the Unicode line-break tests, and line counts and run widths on golden pages are exact.

## Why it matters

Text height is lines x line height. Getting the number of lines right is most of getting text height right.

## What it looks like when done

- `linebreak-batch` and `lines PAGE --bucket B` work.
- `scripts/try_text.sh "some long sentence" 200` prints the lines.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-08-....txt
SPRINT 8: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R8.1** Implement UAX #14 (Unicode 15.0.0) in `src/foldline/layout/linebreak.py` from `third_party/unicode-15.0.0/LineBreak.txt`, read at run time or generated into a table by a script kept in the repository.
- **R8.2** Implement greedy line filling with the font measurements, `white-space` handling and the `lines` command.
- **R8.3** Unskip and pass `tests/test_linebreak.py::test_line_breaking`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 8` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Unicode line-break tests | third_party/unicode-15.0.0/LineBreakTest.txt (7654 cases) via linebreak-batch | 100% of cases | S8.1 |
| 2 | Break structure on random text | 500 random texts (seed from the commit): breaks increasing, inside the text, ending at its length, containing every mandatory break (BK, CR, LF, NL) | 500 of 500 (zero-defect, seed from the commit) | S8.2 |
| 3 | Line counts on golden pages | 'lines PAGE --bucket' count vs the hand-computed 'lines' of every golden element | 100% of elements | S8.3 |
| 4 | Run widths on golden pages | every text run's width vs the runner's own font measurement | 100% within 0.01 px | S8.4 |
| 5 | Line-break speed (information) | all LineBreakTest cases in one batch | reported | S8.5 |
| 6 | Wrapping looks right | scripts/try_text.sh 'some long sentence' 200 prints lines; they break where you expect | plausible (manual) | M8.1 |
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
| 17 | No regressions | every automated check of the prerequisite sprints 0, 1, 2 and 7 re-run (scaled down; the success criteria at full size); requires tags sprint-2, sprint-7 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 8`. The last line
   must say `SPRINT 8: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - M8.1 Wrapping looks right: scripts/try_text.sh 'some long sentence' 200 prints lines; they break where you expect (target: plausible)
3. Commit the work (`git add -A` then `git commit -m "Sprint 8: ..."`).
4. Run `scripts/accept.sh 8` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-8`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 8`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- LineBreakTest cases special-cased.
- A different Unicode version used.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 8` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- Box layout (sprint 9).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-08.md.
We are doing sprint 8 only: "Line breaking", in this folder, on branch work/sprint-8.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 8 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 8 as you go. You are finished only when its last line says
   "SPRINT 8: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, add tests for white-space modes instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
