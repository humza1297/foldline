# Design

> Status: early scaffolding. Nothing below is implemented yet; this describes the intended design.

## The hard problem

Predict every element's geometry for each viewport bucket (360x800, 768x1024, 1440x900)
**without a browser**, accurately enough that swapping a placeholder for the real content causes
no layout shift.

## Principles

1. **Predict geometry per bucket, server-side.** The fold is computed for three fixed buckets.
2. **Refuse to defer when unsure.** Anything the engine cannot predict reliably (unsupported CSS
   such as grid, floats or JS-driven sizing) is never deferred. A wrong prediction may cost
   speed but must never cost stability.
3. **Built from scratch.** HTML tokenizer and tree builder, CSS parser with cascade, specificity
   and media queries, layout engine (block, inline text, a flexbox subset), a font reader that
   parses TrueType/OpenType tables (cmap, hmtx, kern) for line breaking, the fold planner and a
   dependency-aware cache. No html5lib, lxml, BeautifulSoup, tinycss2, cssutils, fontTools or
   layout library.
4. **Thin adapters.** Django and Flask are adapters only; the engine imports neither.
5. **Offline development.** Headless Chromium is used only by a separate capture script run
   beforehand, online, to produce frozen reference fixtures. It is never a runtime or test-time
   dependency.

## Pipeline

```
page bytes ─► HTML tokenizer ─► tree builder ─► DOM (element ids)
stylesheets ─► CSS parser ─► cascade + media queries (per bucket) ─► computed styles
fonts/ ─► font reader (cmap, hmtx, kern) ─► text widths ─► line breaking (UAX #14)
DOM + styles + text widths ─► layout per bucket (block, inline, flex subset)
                             └► unsupported-feature detector: predictable / reason
layout ─► fold planner (cut = viewport height; refuse-to-defer rule)
       ─► placeholders (exact border-box heights) ─► first response + fragments / stream
```

- **Element identity** is the element-only child-index path from `html`
  (`html/body[1]/div[0]`), shared with the fixtures (`docs/interfaces.md` 1.1).
- **Layout** produces, per element, a border box, `predictable` and, if not predictable, a
  `reason`. Descendants of an unpredictable element are unpredictable.
- **The fold planner** marks each element `inline`, `defer` or `never-defer`. Only subtrees that
  are entirely predictable and whose predicted top is at or below the cut are deferred.
- **Placeholders** keep the deferred element's start tag (so its own margins, borders and
  padding stay), remove its content, and reserve its predicted border-box height with a
  `!important` rule. `foldline.js` (under 2 KB, IntersectionObserver) swaps the content in.
- **Streaming** sends the first response, then each fragment in a `<template>`, so one request
  can deliver everything.

## Cache and invalidation

Each cached plan records its dependencies (the page or rendered template, every stylesheet it
uses, every font file used) with content hashes. A change to any dependency makes exactly the
entries that depend on it stale; nothing else is touched. A cache hit must return exactly what a
cold run would.

## Fallback rule

When in doubt the engine answers "unsupported" (exit code 3) or `predictable: false`, and the
element is sent in the first response. The cost is a larger first response, never a layout
shift. Whole pages are refused when the DOM is built by scripts.

## Flexbox subset

To be documented in sprint 11.
