# foldline

A server-side layout-analysis engine for Django and Flask that computes the fold per viewport,
sends above-the-fold content first, and defers the rest behind exact-height placeholders without
causing layout shift.

## Status: early scaffolding, nothing implemented

This repository contains structure, configuration, documentation, stubs, packed reference
test data and an acceptance runner. **The engine is not implemented.** Every engine module
raises `NotImplementedError`, and the engine command line answers "not implemented" (exit code
4). Do not use it for anything yet.

## Principles

1. **The hard problem:** predict element geometry per viewport bucket (360x800, 768x1024,
   1440x900) without a browser, accurately enough that swapping a placeholder for real content
   causes no layout shift.
2. **Refuse to defer when unsure:** anything the engine cannot predict reliably (unsupported CSS
   such as grid, floats or JS-driven sizing) is never deferred. A wrong prediction may cost speed
   but must never cost stability.
3. **Built from scratch:** HTML tokenizer and tree builder, CSS parser with cascade, specificity
   and media queries, layout engine (block, inline text, a flexbox subset), a font reader for
   TrueType/OpenType tables (cmap, hmtx, kern), the fold planner and a dependency-aware cache.
   No html5lib, lxml, BeautifulSoup, tinycss2, cssutils, fontTools or layout library.
4. **Thin adapters:** Django and Flask are adapters only; the engine imports neither.
5. **Offline development:** headless Chromium is used only by a separate capture script, run
   beforehand on an internet-connected machine, to produce frozen reference fixtures. It is never
   a runtime or test-time dependency.

The core has no runtime dependencies and imports with the standard library only (Python 3.11+;
3.12 is the reference). Optional extras: `django`, `flask`, `images` (Pillow), `capture`
(Playwright), `dev` (pytest, ruff).

## Offline development

All later work happens on a Linux machine with no internet. Python packages install from that
machine's pip mirror at the exact versions pinned in `requirements/`; the html5lib and CSS
parsing test suites and the Unicode line-break data are packed in `third_party/`. See
`docs/offline.md`.

```
scripts/setup_offline.sh          # check the machine, create .venv, install the pinned packages, test
scripts/check.sh                  # ruff + pytest
```

## How the work is planned and checked

- 20 sprints (`docs/sprints.md`), each with one measurable milestone, roughly 91–125 hours of
  Claude Code work in total. Sprint 0 runs online first: test pages, the capture script, and the
  frozen Chromium fixtures. After it, three tracks (harness, HTML and CSS, fonts and text) can
  run in parallel and join at sprint 9; the longest chain is about 63–86 hours.
- A protected **acceptance runner**, written before any engine code, decides whether a sprint is
  done: `scripts/accept.sh N`. It measures only against independent references (frozen fixtures,
  hand-computed golden pages, the packed test suites, Unicode data) and recomputes every metric
  itself. See `acceptance/README.md`.
- The success criteria are in `docs/success-criteria.md`; the exact contract between engine and
  runner is `docs/interfaces.md`.
- The human workflow is `docs/workflow.md`; the rules for Claude Code sessions are `CLAUDE.md`.

## License

MIT. Packed third-party data keeps its own licenses (`third_party/README.md`).
