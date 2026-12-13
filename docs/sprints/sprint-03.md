# Sprint 3: HTML tokenizer

| | |
|---|---|
| Phase | Phase 2: HTML tokenizer and tree builder |
| Estimated time | 5–7 hours |
| Runs on | the offline desktop |
| Accepted before starting | sprint 0 accepted, tagged (`sprint-0`) and merged into `main`; `scripts/start_sprint.sh 3` checks this |
| Can run in parallel with | sprints 1, 2, 7 and 8 |

## Goal

The tokenizer passes the html5lib tokenizer tests and survives generated and pathological input.

## Why it matters

Every later step reads the page through the tokenizer. The html5lib tests are the standard, shared answer key used by browser-grade parsers.

## What it looks like when done

- `src/foldline/html/tokenizer.py` implemented; `python -m foldline.cli tokenize-batch`
  answers JSON lines as `docs/interfaces.md` defines.
- `scripts/accept.sh 3` shows S3.1 at 100%.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-03-....txt
SPRINT 3: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R3.1** Implement the WHATWG tokenizer in `src/foldline/html/tokenizer.py` with no third-party code, including character references, all states needed by the tests, and parse errors.
- **R3.2** Implement `tokenize-batch` in `src/foldline/cli.py` exactly as `docs/interfaces.md` defines; a bad input line yields an error object, not a crash.
- **R3.3** Linear-time behaviour on long inputs (S3.4).
- **R3.4** Unskip and pass `tests/test_html.py::test_tokenizer_basic`.

## Metrics and targets

Every check below is run by `scripts/accept.sh 3` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | html5lib tokenizer tests | every test x initial state in third_party/html5lib-tests/tokenizer via tokenize-batch; tokens compared after merging adjacent characters | 100% of cases | S3.1 |
| 2 | Tokenizer parse errors (information) | share of cases whose error codes match the suite, order ignored | reported | S3.2 |
| 3 | Tokenizer robustness | 300 mutated documents (seed from the commit) through tokenize-batch | 300 of 300 valid (zero-defect, seed from the commit) | S3.3 |
| 4 | Tokenizer on pathological input | 6 inputs of ~200 KB (repeated '<', comments, character references, attributes, nesting) | each <= 10 s | S3.4 |
| 5 | Tokenizer speed (information) | all test pages through tokenize-batch | reported | S3.5 |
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
| 16 | No regressions | every automated check of the prerequisite sprints 0 re-run (scaled down; the success criteria at full size); requires tag sprint-0 merged into this branch | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 3`. The last line
   must say `SPRINT 3: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - none in this sprint
3. Commit the work (`git add -A` then `git commit -m "Sprint 3: ..."`).
4. Run `scripts/accept.sh 3` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-3`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 3`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- Test files edited or cases excluded.
- Answers looked up from the test files instead of computed.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 3` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- Tree construction (sprint 4).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-03.md.
We are doing sprint 3 only: "HTML tokenizer", in this folder, on branch work/sprint-3.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 3 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 3 as you go. You are finished only when its last line says
   "SPRINT 3: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, raise the parse-error match rate (S3.2) instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
