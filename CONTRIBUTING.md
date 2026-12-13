# Contributing

foldline is early scaffolding; see the README for its status.

## Dependency rules

- The core (`src/foldline`, except `adapters/` and `images/`) uses the **standard library only**.
  The acceptance runner checks this (C3, C4).
- Never add html5lib, lxml, BeautifulSoup, tinycss2, cssutils, fontTools or any HTML, CSS, font or
  layout library. Parsing, cascade, fonts and layout are built from scratch on purpose.
- Django only in `src/foldline/adapters/django/`, Flask only in `src/foldline/adapters/flask/`,
  Pillow only in `src/foldline/images/`.
- Development tools and extras are pinned exactly in `requirements/` and installed from the
  offline machine's pip mirror. Changing them is a protected change (`docs/offline.md`,
  "Changing pinned dependencies").
- Playwright is only for `tools/capture_fixtures.py`, run online; it is not pinned.

## Workflow

- Work happens in sprints (`docs/sprints.md`). Each sprint has one milestone and is accepted only
  when `scripts/accept.sh N` ends with `SPRINT N: AUTOMATED CHECKS ACCEPTED`, after which the
  human commits and tags `sprint-N` (`docs/workflow.md`).
- Files listed in `acceptance/protected.txt` change only on purpose, in a separate commit,
  followed by a new `acceptance-vN` tag recorded in `docs/decisions.md`.
- Before pushing: `scripts/check.sh` (ruff and pytest). CI runs the same at the pinned
  versions.
- Tests are never deleted or skipped to make a sprint pass. Skips name the sprint that
  implements the feature (`@pytest.mark.skip(reason="sprint 9: block layout")`).
- Test pages need a recorded, permissive license (`testpages/README.md`). No third-party
  application code without permission.
