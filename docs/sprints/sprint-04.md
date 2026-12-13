# Sprint 4: HTML tree builder

| | |
|---|---|
| Phase | Phase 2: HTML tokenizer and tree builder |
| Estimated time | 5–7 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprint 3 accepted, tagged (`sprint-3`) and merged into `main`; `scripts/start_sprint.sh 4` checks this |
| Can run in parallel with | sprints 1, 2, 7 and 8 |

## Goal

The tree builder agrees with the html5lib tree-construction tests (agreed subset) and produces exactly Chromium's element list for every test page.

## Why it matters

Element ids, styles and layout all hang off the tree. If the tree differs from the browser's, every later comparison is off.

## What it looks like when done

- `tree`, `tree-batch` and `ids` commands work.
- `python -m foldline.cli ids testpages/handwritten/PAGE.html` prints the same list as the
  fixture's elements.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-04-....txt
SPRINT 4: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R4.1** Implement the tree builder in `src/foldline/html/tree.py` (insertion modes, adoption agency, foster parenting, implied tags) with scripting off.
- **R4.2** Implement `element_id` exactly as `docs/interfaces.md` section 1.1 and the `tree`, `tree-batch` and `ids` commands.
- **R4.3** Unskip and pass `tests/test_html.py::test_tree_builder_basic`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 4` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | html5lib tree-construction tests (agreed subset) | full documents, scripting off (1592 cases) via tree-batch; html5lib dump compared exactly | >= 99.0% of cases | S4.1 |
| 2 | Excluded tree cases (information) | fragment and scripting-on cases are outside the agreed subset | reported | S4.2 |
| 3 | Element ids match Chromium's DOM | engine 'ids PAGE' vs the fixture's element list, every page except js-dom pages | 100% of pages | S4.3 |
| 4 | Tree builder robustness | 300 mutated documents (seed from the commit) via tree-batch: a tree with html, head and body (or frameset) | 300 of 300 (zero-defect, seed from the commit) | S4.4 |
| 5 | Parse time per page | wall time of 'ids PAGE' for every page | max <= 10 s | S4.5 |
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
| 16 | No regressions | every automated check of the prerequisite sprints 0 and 3 re-run (scaled down; the success criteria at full size); requires tag sprint-3 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 4`. The last line
   must say `SPRINT 4: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - none in this sprint
3. Commit the work (`git add -A` then `git commit -m "Sprint 4: ..."`).
4. Run `scripts/accept.sh 4` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-4`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 4`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- Cases removed from the agreed subset.
- Page-specific special cases.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 4` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- Fragment parsing and scripting-on cases (outside the agreed subset).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-04.md.
We are doing sprint 4 only: "HTML tree builder", in this folder, on branch work/sprint-4.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 4 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 4 as you go. You are finished only when its last line says
   "SPRINT 4: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, pass more of the agreed subset beyond 99% instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
