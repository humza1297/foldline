# Sprint 5: CSS parser and selectors

| | |
|---|---|
| Phase | Phase 3: CSS parser, cascade and media queries |
| Estimated time | 5–6 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprint 4 accepted, tagged (`sprint-4`) and merged into `main`; `scripts/start_sprint.sh 5` checks this |
| Can run in parallel with | sprints 1, 2, 7 and 8 |

## Goal

The CSS parser passes css-parsing-tests, specificity is exact, and selectors match exactly the elements a browser matches.

## Why it matters

Styles decide every size on the page. The parser must read real-world CSS without falling over, and selectors must pick exactly the right elements.

## What it looks like when done

- `css-batch`, `specificity-batch` and `select-batch` work.
- Every test page's stylesheets parse (S5.4).

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-05-....txt
SPRINT 5: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R5.1** Implement CSS Syntax Level 3 parsing in `src/foldline/css/parser.py` with output in the css-parsing-tests JSON format for every agreed mode.
- **R5.2** Implement selectors (Level 4 subset used by the tables and test pages) and specificity.
- **R5.3** Unskip and pass `tests/test_css.py::test_parser_and_specificity`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 5` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | css-parsing-tests | 9 agreed files (277 cases) via css-batch --mode; JSON compared exactly | 100% of cases | S5.1 |
| 2 | Specificity exact | acceptance/data/specificity.json (hand-written table) via specificity-batch | 100% of selectors | S5.2 |
| 3 | Selector matching | acceptance/data/selectors.json against acceptance/data/selectors.html via select-batch | 100% of selectors | S5.3 |
| 4 | Every test-page stylesheet parses | <style> contents and linked .css files of every page via css-batch --mode stylesheet | 100% of stylesheets | S5.4 |
| 5 | CSS parser robustness | 300 mutated stylesheets (seed from the commit) via css-batch --mode stylesheet | 300 of 300 (zero-defect, seed from the commit) | S5.5 |
| 6 | Reference interpreter | sys.version_info of the runner and engine | 3.12 | C1 |
| 7 | Protected files unchanged | git: working tree vs. the newest annotated acceptance-vN tag (acceptance/protected.txt read from the tag) | 0 changes | C2 |
| 8 | No forbidden dependencies | AST import scan of src/foldline; pyproject dependency lists | 0 problems | C3 |
| 9 | Core imports with the standard library only | subprocess: python -I -S imports every core module, then checks sys.modules | 0 errors | C4 |
| 10 | foldline.js size | file size of src/foldline/static/foldline.js | < 2048 bytes | C5 |
| 11 | ruff | python -m ruff check . | 0 findings | C6 |
| 12 | pytest | python -m pytest (includes the acceptance self-tests) | exit 0 | C7 |
| 13 | No skipped tests for this or a prerequisite sprint | JUnit XML from C7: skip reasons must name a sprint that is neither this one nor one of its prerequisites (acceptance/sprintdeps.py) | 0 skips | C8 |
| 14 | Scaffold tests kept and enabled | acceptance/required_tests.txt against the JUnit XML from C7 | 0 problems | C9 |
| 15 | Work committed | git status --porcelain | clean | C10 |
| 16 | No regressions | every automated check of the prerequisite sprints 0, 3 and 4 re-run (scaled down; the success criteria at full size); requires tag sprint-4 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 5`. The last line
   must say `SPRINT 5: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - none in this sprint
3. Commit the work (`git add -A` then `git commit -m "Sprint 5: ..."`).
4. Run `scripts/accept.sh 5` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-5`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 5`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- The reference tables in `acceptance/data/` edited.
- Unknown selectors silently treated as matching nothing without being listed.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 5` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- The cascade and computed values (sprint 6).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-05.md.
We are doing sprint 5 only: "CSS parser and selectors", in this folder, on branch work/sprint-5.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 5 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 5 as you go. You are finished only when its last line says
   "SPRINT 5: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, support more selectors used by the test pages instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
