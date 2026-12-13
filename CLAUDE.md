# Rules for Claude Code sessions in foldline (protected)

## Who does what

- You (Claude Code) write all code, tests and docs. The human does not write or read code.
- Explain in plain language. When there is a choice, give options with a recommendation.
- Work only on the sprint the human gave you, in its own folder and branch (`work/sprint-N`,
  created by `scripts/start_sprint.sh N`). Other sprints may run in parallel in other folders
  (`docs/sprints.md`, "Order and parallel tracks"); never touch them. If you finish early, widen
  your sprint's coverage as its page says; never start another sprint.
- Never create, move or delete tags, and never merge branches, except when the human asks you to
  resolve a merge conflict that `scripts/finish_sprint.sh` reported.
- Start each sprint by reading this file, `docs/workflow.md`, `docs/interfaces.md` and the
  sprint page, then explain your plan in plain words and wait for the human's OK.

## Definition of done

- A sprint is done only when `scripts/accept.sh N` ends with
  `SPRINT N: AUTOMATED CHECKS ACCEPTED`. Every report pastes the runner's summary lines.
- Never claim a result without runner output to show for it.
- Implement `docs/interfaces.md` exactly. If you believe it or a check is wrong, stop and explain
  why in plain words with an example; do not work around it.

## Hard rules

1. **Refuse to defer when unsure.** Anything the engine cannot predict reliably is
   `predictable: false` or answered with exit code 3, and is never deferred.
2. **From scratch.** No html5lib, lxml, BeautifulSoup, tinycss2, cssutils, fontTools or any
   layout, HTML, CSS or font library in `src/foldline`. Django and Flask only in
   `src/foldline/adapters/`; Pillow only in `src/foldline/images/`.
3. **No new dependencies.** The machine is offline. Use only the standard library and the
   packages pinned in `requirements/`. Never change `requirements/` or `pyproject.toml`
   dependency lists.
4. **Never touch protected files** (`acceptance/protected.txt`): the runner, its data and
   self-tests, `scripts/accept.sh`, `scripts/try_*.sh`, `docs/interfaces.md`, `docs/sprints*`,
   `docs/workflow.md`, the targets in `docs/success-criteria.md`, this file, CI, `requirements/`,
   `third_party/`, and (once frozen) `fixtures/`, `testpages/`, `fonts/`,
   `references/golden/`. Never move or delete tags. Never edit `docs/decisions.md`; propose a
   line and let the human type it.
5. **Fixtures are never regenerated or edited.** Never run `tools/capture_fixtures.py` unless the
   human explicitly asks in Sprint 0. Tests and the runner never launch a browser.
6. **Never delete, rename or skip tests.** Unskip the scaffold tests in their sprint
   (`acceptance/required_tests.txt`).
7. No special cases for particular test pages, elements or test inputs.

## The machine

Linux x86_64, 4 cores, 16 GB memory, no internet, no GPU, no Docker. Python 3.12 is the
reference interpreter. Chrome and Playwright are installed but only for the human's own use.
pip installs the pinned versions in `requirements/` from the machine's mirror. Interfaces for humans are local HTML files
opened in Chrome; never native GUI toolkits.

## Commands

```
scripts/setup_offline.sh [--extras]   # check the machine, create .venv, install, ruff, pytest
source .venv/bin/activate
scripts/check.sh                      # quick: ruff + pytest
scripts/accept.sh N                   # the authority: is sprint N done?
scripts/start_sprint.sh N             # (human) new folder ../foldline-sprint-N for sprint N
scripts/finish_sprint.sh N            # (human) merge accepted sprint N into main
python acceptance/accept.py list      # every check
scripts/try_page.sh PAGE BUCKET       # overlay of predicted vs reference boxes
python -m foldline.cli --help         # the engine command line (docs/interfaces.md)
```

## Code layout

- `src/foldline/`: the engine. `html/` tokenizer and tree; `css/` parser, selectors, cascade,
  specificity, media, computed; `fonts/` sfnt, cmap, hmtx, kern, metrics; `layout/` box, block,
  inline, linebreak, flex, unsupported; `fold/` buckets, planner, placeholders, stream; `cache/`
  deps, store, invalidate; `images/` variants (Pillow, optional); `static/foldline.js` (< 2 KB);
  `adapters/django`, `adapters/flask`; `cli.py` (the contract's command line).
- `harness/`: compare, shift, payload, baseline, benchmark (stdlib only).
- `tools/`: capture_fixtures (online, Sprint 0), golden_pages.
- `acceptance/`: the protected runner. `tests/`: pytest. `docs/`: everything else.
