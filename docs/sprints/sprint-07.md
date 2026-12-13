# Sprint 7: Font reader

| | |
|---|---|
| Phase | Phase 4: font reader and line breaking |
| Estimated time | 4–6 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprint 0 accepted, tagged (`sprint-0`) and merged into `main`; `scripts/start_sprint.sh 7` checks this |
| Can run in parallel with | sprints 1, 2, 3, 4, 5 and 6 |

## Goal

The engine reads the bundled font's tables and measures text exactly like the runner's independent reader.

## Why it matters

Line breaks depend on how wide each word is. Widths come from the font file itself.

## What it looks like when done

- `font-info`, `font-kern`, `font-batch` and `font-metrics` work on `fonts/*.ttf`.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-07-....txt
SPRINT 7: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R7.1** Implement `src/foldline/fonts/` (sfnt table directory, cmap formats 4 and 12 at least, hhea, hmtx, OS/2, kern) with no font library.
- **R7.2** Implement the width model of `docs/interfaces.md` (no shaping).
- **R7.3** Corrupt fonts give exit 3 (unsupported), never a crash or a hang.
- **R7.4** Unskip and pass `tests/test_fonts.py::test_font_reader`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 7` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Glyph mapping exact | every cmap code point (plus unmapped ones) via font-batch vs the runner's own reader | 100% of strings | S7.1 |
| 2 | Advance widths exact | font-info advances for every glyph vs the runner's hmtx reading | 100% of glyphs | S7.2 |
| 3 | Kerning pairs exact | font-kern vs the runner's kern-table reading | identical sets | S7.3 |
| 4 | Text widths exact | 1000 random strings and sizes (seed from the commit) via font-batch | 1000 of 1000 within 1e-6 px (zero-defect, seed from the commit) | S7.4 |
| 5 | Font metrics exact | font-info: units per em, glyph count, hhea and OS/2 vertical metrics, table list | identical | S7.5 |
| 6 | Font reader robustness | 100 corrupted copies of the font (seed from the commit) through font-info | 100 of 100: exit 0 or 3 within 10 s (zero-defect, seed from the commit) | S7.6 |
| 7 | Font measuring speed (information) | 1000 strings via font-batch | reported | S7.7 |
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
| 18 | No regressions | every automated check of the prerequisite sprints 0 re-run (scaled down; the success criteria at full size); requires tag sprint-0 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 7`. The last line
   must say `SPRINT 7: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - none in this sprint
3. Commit the work (`git add -A` then `git commit -m "Sprint 7: ..."`).
4. Run `scripts/accept.sh 7` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-7`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 7`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- Widths read from a precomputed table instead of the font file.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 7` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- GPOS kerning and ligatures (not supported; the capture uses the same font).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-07.md.
We are doing sprint 7 only: "Font reader", in this folder, on branch work/sprint-7.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 7 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 7 as you go. You are finished only when its last line says
   "SPRINT 7: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, support more cmap formats instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
