# Sprint 0: Test pages, capture script and frozen fixtures (online)

| | |
|---|---|
| Phase | Phase 0: before the sessions (online) |
| Estimated time | 4–6 hours |
| Runs on | an internet-connected Linux machine (or WSL), not the offline desktop |
| Accepted before starting | nothing; this is the first sprint (the scaffold is committed and tagged `acceptance-v1`) |
| Can run in parallel with | none: every other sprint comes before or after it |

## Goal

Have 30+ licensed test pages, a working capture script, and Chromium fixtures for every page and bucket, captured with the bundled font, committed and frozen.

## Why it matters

Everything later is measured against these fixtures. They are the 'answer key': what a real browser actually did. If they are wrong or keep changing, no later number means anything, so they are made once, checked, and then locked.

## What it looks like when done

- `testpages/manifest.json` lists 30+ pages with source, license and categories;
  the pages sit in `testpages/handwritten/`, `testpages/golden/`, `testpages/django-admin/`
  and `testpages/template-sites/` (local copies of their CSS and images next to them).
- `fonts/` holds one OFL font file and its license file.
- `tools/capture_fixtures.py` is implemented (`python tools/capture_fixtures.py --help`).
- `fixtures/<page-id>/<bucket>.json` exists for every page and bucket.
- Example: `scripts/accept.sh 0` ends with `SPRINT 0: AUTOMATED CHECKS ACCEPTED`.

Example of the runner's last lines:

```
[PASS] REG            target: prerequisite sprints still pass  |  measured: ...
[MANUAL] ...
report saved to harness/results/accept/sprint-00-....txt
SPRINT 0: AUTOMATED CHECKS ACCEPTED
```

## Requirements

- **R0.1** You (the human) add one font with a license that permits bundling (for example SIL Open Font License) to `fonts/`, with its license file. Prefer a font whose kerning is in a `kern` table (see `fonts/README.md`).
- **R0.2** You supply or approve at least 30 test pages meeting the minimums in `docs/interfaces.md` section 2, with a license recorded for every page that is not your own. Claude Code may write handwritten and golden pages for you to approve.
- **R0.3** Claude Code implements `tools/capture_fixtures.py` exactly as `docs/interfaces.md` section 3 defines (capture conditions, fonts-dir-only, schema, element ids), including `--check-determinism`.
- **R0.4** The capture script never imports foldline and is never run by tests or the runner.
- **R0.5** Every page loads with no network access; local copies replace remote assets.
- **R0.6** Fixtures for every page and bucket are captured with one Chromium and one Playwright version, committed, and then frozen with a new acceptance tag (M0.5).
- **R0.7** `third_party/SHA256SUMS` still verifies.

## Metrics and targets

Every check below is run by `scripts/accept.sh 0` except the manual ones (M...), which you do
yourself without reading code. "Zero-defect" checks use generated inputs seeded from the commit,
so they cannot be tuned in advance, and cannot be waived in `docs/decisions.md`.

| # | Metric | How it is measured | Target | Check |
|---|---|---|---|---|
| 1 | Test pages | pages in testpages/manifest.json whose file exists | >= 30 | S0.1 |
| 2 | Manifest and licenses | every page listed once, allowed license, origin recorded, UTF-8, no unlisted pages | 0 problems | S0.2 |
| 3 | Page coverage | pages per category (manifest) and long pages (mobile height >= 2 viewports) | every minimum met; >= 10 long pages | S0.3 |
| 4 | Fixtures complete and valid | fixtures/<page>/<bucket>.json for every page and bucket, schema-validated by the runner | 100% of page x bucket | S0.4 |
| 5 | Fixtures match the pages | fixture page_sha256 equals sha256 of the page file | 100% | S0.5 |
| 6 | One Chromium and Playwright version | chromium_version and playwright_version across all fixtures | exactly one of each | S0.6 |
| 7 | Bundled font | fonts/ has >= 1 .ttf/.otf plus a license file; the runner's reader reads it; fixtures were captured with exactly these font files (sha256) | all true | S0.7 |
| 8 | Packed files intact | third_party/SHA256SUMS | 0 mismatches | S0.8 |
| 9 | Capture script implemented | tools/capture_fixtures.py: --help works, imports playwright, never imports foldline, no 'not implemented' | all true | S0.9 |
| 10 | Pages work offline | no page loads a resource from the network (src=, <link href>, url(), @import) | 0 pages | S0.10 |
| 11 | Page list approved | Read testpages/manifest.json in the editor: every page is one you are allowed to use | approved (manual) | M0.1 |
| 12 | Fixtures look right | scripts/try_page.sh PAGE 360x800 for 3 pages; open the HTML file in Chrome; the green boxes sit on the page's elements | 3 of 3 look right (manual) | M0.2 |
| 13 | Capture is repeatable | python tools/capture_fixtures.py --check-determinism --page PAGE for 3 pages | DETERMINISTIC (manual) | M0.3 |
| 14 | Font license read | Open the license file in fonts/; it is the SIL Open Font License (or equally permissive) | yes (manual) | M0.4 |
| 15 | References frozen | After committing: git tag -a acceptance-v2 -m 'Fixtures frozen' and add the RETAG line to docs/decisions.md (docs/workflow.md) | tag exists (manual) | M0.5 |
| 16 | Reference interpreter | sys.version_info of the runner and engine | 3.12 | C1 |
| 17 | Protected files unchanged | git: working tree vs. the newest annotated acceptance-vN tag (acceptance/protected.txt read from the tag) | 0 changes | C2 |
| 18 | No forbidden dependencies | AST import scan of src/foldline; pyproject dependency lists | 0 problems | C3 |
| 19 | Core imports with the standard library only | subprocess: python -I -S imports every core module, then checks sys.modules | 0 errors | C4 |
| 20 | foldline.js size | file size of src/foldline/static/foldline.js | < 2048 bytes | C5 |
| 21 | ruff | python -m ruff check . | 0 findings | C6 |
| 22 | pytest | python -m pytest (includes the acceptance self-tests) | exit 0 | C7 |
| 23 | No skipped tests for this or a prerequisite sprint | JUnit XML from C7: skip reasons must name a sprint that is neither this one nor one of its prerequisites (acceptance/sprintdeps.py) | 0 skips | C8 |
| 24 | Scaffold tests kept and enabled | acceptance/required_tests.txt against the JUnit XML from C7 | 0 problems | C9 |
| 25 | Work committed | git status --porcelain | clean | C10 |
| 26 | No regressions | no prerequisite sprints | all PASS | REG |

## How you verify it

1. In your own terminal (not through Claude Code), run `scripts/accept.sh 0`. The last line
   must say `SPRINT 0: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks:
   - M0.1 Page list approved: Read testpages/manifest.json in the editor: every page is one you are allowed to use (target: approved)
   - M0.2 Fixtures look right: scripts/try_page.sh PAGE 360x800 for 3 pages; open the HTML file in Chrome; the green boxes sit on the page's elements (target: 3 of 3 look right)
   - M0.3 Capture is repeatable: python tools/capture_fixtures.py --check-determinism --page PAGE for 3 pages (target: DETERMINISTIC)
   - M0.4 Font license read: Open the license file in fonts/; it is the SIL Open Font License (or equally permissive) (target: yes)
   - M0.5 References frozen: After committing: git tag -a acceptance-v2 -m 'Fixtures frozen' and add the RETAG line to docs/decisions.md (docs/workflow.md) (target: tag exists)
3. Commit the work (`git add -A` then `git commit -m "Sprint 0: ..."`).
4. Run `scripts/accept.sh 0` again: C10 now checks the work is committed. It must end with the
   ACCEPTED line. Then type `git tag sprint-0`.
5. In the main `foldline` folder, run `scripts/finish_sprint.sh 0`: it merges the accepted sprint into `main`, so the sprints that need it can start.

## Not done if

- Fewer than 30 pages, or a page whose license is not recorded.
- Fixtures captured without the bundled font (the font_config would show it).
- Fixtures edited by hand or by a script other than the capture script.
- The acceptance-v2 tag (freezing the fixtures) was not created and recorded.
- A test was deleted, renamed or skipped, or a protected file changed (C2, C8, C9).
- A reference was regenerated or edited (fixtures, golden pages, packed suites, tables).
- A feature is silently refused: the engine answers 'unsupported' or `predictable: false` where it should work, just to pass a check.
- Claude Code says it is done but `scripts/accept.sh 0` was not run in your own terminal, or its last line is not the ACCEPTED line.

## Not part of this sprint

- Any engine code (src/foldline).
- The harness (sprints 1-2).
- Hand-computed golden expectations (sprint 2).
- Work belonging to any other sprint, even one running in parallel in another folder.

## Prompt to start the sprint

```text
Read CLAUDE.md, docs/workflow.md, docs/interfaces.md and docs/sprints/sprint-00.md.
We are doing sprint 0 only: "Test pages, capture script and frozen fixtures (online)", in this folder, on branch work/sprint-0.
Other sprints may be in progress in other folders; leave their work alone.

1. First explain your plan in plain language, without code: the steps in order, what each
   produces, and any decision I must make, each with options and your recommendation.
   Wait for my OK before writing code.
2. Then implement it step by step, implementing docs/interfaces.md exactly. Unskip the tests
   listed for sprint 0 in acceptance/required_tests.txt.
3. Never edit protected files (acceptance/protected.txt), never move tags, never edit
   docs/decisions.md, never delete or skip tests, never add dependencies, never regenerate or
   edit fixtures, golden references, packed test suites or reference tables.
4. Run scripts/accept.sh 0 as you go. You are finished only when its last line says
   "SPRINT 0: AUTOMATED CHECKS ACCEPTED". Paste the runner's summary in your report.
   If you finish early, add more pages in the weakest categories (S0.3 shows the counts) instead of starting another sprint.
5. If you believe a check is wrong, stop and explain it to me in plain words with an example;
   do not work around it.
6. At the end, list the manual checks for this sprint with the exact commands and what I
   should see, and propose a commit message.
```
