# fixtures/

Frozen Chromium reference data: one file per test page per bucket,
`fixtures/<page-id>/<bucket>.json` (for example `fixtures/handwritten/long-text/360x800.json`).

- Produced only by `tools/capture_fixtures.py` in Sprint 0, on an internet-connected machine,
  with the font in `fonts/`. Committed, then frozen with tag `acceptance-v2`.
- Never edited and never regenerated afterwards; tests and the acceptance runner never launch a
  browser.
- The schema (format 1), the capture conditions and the element ids are defined in
  `docs/interfaces.md` section 3: page path and sha256, viewport, device scale factor 1,
  Chromium and Playwright versions, font configuration, document size, every element's border
  box and computed style, and the layout-shift and LCP entries.

Empty until Sprint 0.
