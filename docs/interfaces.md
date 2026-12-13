# Interfaces (protected)

This is the contract between the engine (`src/foldline`), the harness (`harness/`), the capture
script (`tools/capture_fixtures.py`) and the acceptance runner (`acceptance/`). The runner talks
to foldline **only** through what this page defines. If the engine and this page disagree, the
engine is wrong. Changing this page is a protected change (see `docs/workflow.md`).

Every example below is literal: field names, value types and orders are binding.

## 1. Conventions

- **Units.** All geometry is in CSS px, as floats. Boxes are **border boxes** relative to the
  top-left of the document (not the viewport): `{"x": 0.0, "y": 120.5, "width": 360.0,
  "height": 48.0}`.
- **Buckets.** Exactly three, named `WIDTHxHEIGHT`: `360x800`, `768x1024`, `1440x900`. The
  mobile bucket is `360x800`.
- **JSON.** UTF-8, non-ASCII escaped (`ensure_ascii`), one document per command unless the
  command is a batch command. Extra top-level keys are allowed only where this page says so
  (`timing_ms` on `plan` and `cache-plan`).
- **Paths.** Page ids and fixture paths use `/` on every platform.

### 1.1 Element identity

Every element is named by its **element id**: the path of element-only child indexes from the
root element.

- The root is `html`.
- Every further step is `localName[i]`, where `i` is the 0-based index of the element among
  **all element children** of its parent (text, comments and other nodes are not counted;
  elements of every tag are counted).
- `localName` is the DOM local name in lower case (`div`, `svg`, `path`).
- The contents of `<template>` are not part of the tree and have no ids.

Example: in `<html><head></head><body><div></div><p><b></b></p></body></html>` the ids are
`html`, `html/head[0]`, `html/body[1]`, `html/body[1]/div[0]`, `html/body[1]/p[1]`,
`html/body[1]/p[1]/b[0]`.

Fixtures list elements in **document order** (pre-order). The engine's `ids`, `layout` and
`plan` outputs use the same ids in the same order.

### 1.2 Counted elements

Metrics count the **rendered elements of the body subtree, body included**: elements whose
reference box is not `null` and whose id is `html/body[k]` or starts with `html/body[k]/`.
Elements of `head`, and elements with `display: none` (box `null`), are not counted.

## 2. Test pages: `testpages/manifest.json`

```json
{
  "format": 1,
  "pages": [
    {
      "id": "handwritten/long-text",
      "file": "handwritten/long-text.html",
      "source": "own",
      "license": "own",
      "origin": "",
      "categories": ["text", "block"],
      "js_sized": [],
      "notes": "Three long paragraphs that wrap differently per bucket."
    }
  ]
}
```

- `id` is `file` without `.html`. Every `*.html` under `testpages/` is listed exactly once.
- `source`: `own`, `django-admin` or `template-site`.
- `license`: `own`, `MIT`, `BSD-2-Clause`, `BSD-3-Clause`, `Apache-2.0`, `CC0-1.0`,
  `CC-BY-4.0`, `Unlicense`, `ISC` or `0BSD`. `origin` (URL or description) is required unless
  the license is `own`.
- `categories` (non-empty) from: `block`, `text`, `image-grid`, `flex`, `mixed-fonts`, `nested`,
  `golden`, `cascade`, `media`, `django-admin`, `template-site`, `own-site`, `table`, `forms`,
  `unsupported-grid`, `unsupported-float`, `unsupported-js`, `unsupported-other`, `js-dom`.
  A page is **supported** if it has none of the five `unsupported-*`/`js-dom` categories.
  `js-dom`: scripts build or rebuild the DOM, so element ids differ from the source.
- `js_sized`: ids of elements whose size is set by script (the engine must flag them).
- Pages are UTF-8 and load nothing from the network (no `http:`, `https:` or `//` in `src=`,
  `<link href>`, `url()` or `@import`). Local stylesheets, images and fonts sit next to the page.

Minimum coverage (Sprint 0): 30 pages, of which `text` 3, `image-grid` 2, `flex` 3,
`mixed-fonts` 2, `nested` 2, `django-admin` 3, `template-site` 3, `golden` 5,
`unsupported-grid` 1, `unsupported-float` 1, `unsupported-js` 1; and at least 10 **long pages**
(mobile `scroll_height` >= 2 x 800).

## 3. Fixtures: `fixtures/<page-id>/<bucket>.json`

Produced only by `tools/capture_fixtures.py` (Sprint 0), committed, then frozen.

### 3.1 Capture conditions

- Headless Chromium through Playwright, one fresh browser context per page and bucket.
- Viewport = the bucket; `device_scale_factor` 1; `is_mobile` false; `has_touch` false.
- Media: type `screen`, `prefers-color-scheme: light`, `prefers-reduced-motion: no-preference`,
  `hover: hover`, `pointer: fine`, `color` (8 bits), resolution `1dppx`.
- **Fonts:** Chromium may use only the font files in `fonts/` (on Linux: a private fontconfig
  file listing only that folder; generic families map to the bundled font). The engine has the
  same fonts, so both sides measure text with the same font.
- The page is loaded from `file://`, then the script waits for the `load` event,
  `document.fonts.ready` and two animation frames, scrolls to the bottom and back to the top,
  waits 500 ms, and records.
- Layout-shift and LCP entries come from `PerformanceObserver` with `buffered: true`.

### 3.2 Schema (format 1)

```json
{
  "format": 1,
  "page": "handwritten/long-text",
  "page_sha256": "9f2c...64 hex digits...",
  "bucket": "360x800",
  "viewport": {"width": 360, "height": 800},
  "device_scale_factor": 1,
  "chromium_version": "131.0.6778.33",
  "playwright_version": "1.49.0",
  "captured_at": "2026-12-20T10:00:00Z",
  "font_config": {"mode": "fonts-dir-only",
                  "fonts": [{"file": "SomeFont-Regular.ttf", "sha256": "..."}]},
  "document": {"scroll_width": 360, "scroll_height": 2410.5},
  "elements": [
    {"id": "html", "tag": "html", "box": {"x": 0, "y": 0, "width": 360, "height": 2410.5},
     "style": {"display": "block", "...": "every property in 3.3"}},
    {"id": "html/head[0]", "tag": "head", "box": null},
    {"id": "html/body[1]", "tag": "body",
     "box": {"x": 8, "y": 8, "width": 344, "height": 2394.5}, "style": {"...": "..."}}
  ],
  "layout_shift_entries": [{"value": 0.0, "start_time": 120.4, "had_recent_input": false,
                            "sources": []}],
  "lcp_entries": [{"start_time": 98.1, "size": 12000, "element": "html/body[1]/h1[0]"}]
}
```

- `elements` lists **every** element (rendered or not) in document order; child indexes of
  each parent are exactly `0..n-1`.
- `box` is the border box from `getBoundingClientRect()` plus the scroll offset, or `null` when
  the element generates no box (`display: none`, or inside such an element, or in `head`).
- `style` is present for every rendered element and holds `getComputedStyle()` values as
  strings for every property in 3.3.
- `page_sha256` is the sha256 of the page file's bytes.

### 3.3 Recorded style properties

Cascade properties (compared in Sprint 6): `display position float clear box-sizing visibility
font-family font-size font-weight font-style line-height white-space text-align text-transform
letter-spacing word-spacing overflow-x overflow-y flex-direction flex-wrap justify-content
align-items align-self flex-grow flex-shrink flex-basis border-top-width border-right-width
border-bottom-width border-left-width border-top-style border-right-style border-bottom-style
border-left-style`.

Layout properties (recorded, not compared as styles): `margin-top margin-right margin-bottom
margin-left padding-top padding-right padding-bottom padding-left width height`.

Values are compared after lower-casing and collapsing spaces; `font-family` lists drop quotes;
`Npx` values are rounded to 2 decimals.

## 4. Golden references: `references/golden/<name>.json`

Hand-computed expectations for `testpages/golden/<name>.html` (category `golden`). Each box
carries a `why`: the arithmetic that produces it.

```json
{
  "format": 1,
  "page": "golden/two-blocks",
  "requires": ["block"],
  "buckets": {
    "360x800": {"elements": [
      {"id": "html/body[1]/div[0]", "box": {"x": 0, "y": 0, "width": 360, "height": 100},
       "why": "body margin 0; div height 100px; width = viewport 360"},
      {"id": "html/body[1]/p[1]", "box": {"x": 10, "y": 100, "width": 340, "height": 40},
       "why": "margin 0 10px; 2 lines x line-height 20px", "lines": 2}
    ]},
    "768x1024": {"elements": []},
    "1440x900": {"elements": []}
  }
}
```

`requires` is a subset of `block`, `inline`, `flex`. Every counted element of the page's
fixture must appear. Golden boxes must agree with the Chromium fixture within 1.0 px (Sprint 2)
and the engine must match the golden boxes within 0.01 px (sprints 9, 10, 11).

## 5. Engine command line

```
python -m foldline.cli COMMAND [arguments] [--fonts DIR] [--json]
```

### 5.1 Rules for every command

| Exit code | Meaning |
|---|---|
| 0 | success; the answer is on stdout |
| 1 | internal error (a bug); a message on stderr |
| 2 | usage error (bad arguments) |
| 3 | **unsupported**: a deliberate, explicit "I cannot answer this reliably" |
| 4 | not implemented yet |

- "Unsupported" is an answer, never a guess. A command that cannot answer reliably exits 3 or
  marks the element `predictable: false`; it never invents numbers.
- `--fonts DIR`: the only fonts the engine may use (default `./fonts`). All text is measured
  with fonts from this folder; a `font-family` naming no font there falls back to the first
  font file in sorted order (the same rule the capture uses).
- `--json` is accepted everywhere; output is JSON except `tree` (text) and `first-response`
  (raw bytes).
- **Batch commands** (`*-batch`) read JSON Lines on stdin and write exactly one JSON line per
  input line, in order. A single bad input gives an error object on its line (for example
  `{"error": "..."}`), never a crash of the whole batch.
- Page commands take a page path; relative stylesheet and font URLs resolve against it.

### 5.2 Commands

**`tokenize-batch`** (sprint 3). In: `{"input": "<p class=a>hi", "initial_state": "Data state",
"last_start_tag": null}`. `initial_state` is one of the html5lib-tests names (`Data state`,
`PLAINTEXT state`, `RCDATA state`, `RAWTEXT state`, `Script data state`, `CDATA section state`).
Out: `{"output": [["StartTag", "p", {"class": "a"}], ["Character", "hi"]], "errors":
[{"code": "eof-in-tag", "line": 1, "col": 13}]}` with tokens exactly as in html5lib-tests
(`["DOCTYPE", name, public_id, system_id, correctness]`, `["StartTag", name, attrs]` or
`["StartTag", name, attrs, true]` when self-closing, `["EndTag", name]`, `["Comment", data]`,
`["Character", data]`). Adjacent Character tokens may be split; the runner merges them.

**`tree PAGE`** (sprint 4). The document in the html5lib tree-construction dump format (the
`#document` section of a `.dat` test), as text.

**`tree-batch`** (sprint 4). In: `{"data": "<p>hi", "scripting": false}`. Out:
`{"tree": "| <html>\n|   <head>\n|   <body>\n|     <p>\n|       \"hi\""}`.

**`ids PAGE`** (sprint 4). Out: `{"ids": ["html", "html/head[0]", "html/body[1]", ...]}` in
document order. Must equal the fixture's element list for every non-`js-dom` page.

**`css-batch --mode MODE`** (sprint 5). MODE is `component_value_list`, `one_component_value`,
`declaration_list`, `blocks_contents`, `one_declaration`, `one_rule`, `rule_list`, `stylesheet`
or `an_plus_b`. In: `{"input": "a{b:c}"}`. Out: `{"output": <the JSON css-parsing-tests expects
for that file>}`. For `stylesheet` the output is a list.

**`specificity-batch`** (sprint 5). In: `{"selector": "#top > nav a"}`. Out:
`{"specificity": [1, 0, 2]}` (Selectors Level 4, including `:is()`, `:not()`, `:where()`,
`:nth-child(An+B of S)` and pseudo-elements). Table: `acceptance/data/specificity.json`.

**`select-batch PAGE`** (sprint 5). In: `{"selector": "li:nth-child(2n+1)"}`. Out:
`{"ids": [...]}`: the ids of matching elements in document order. Table:
`acceptance/data/selectors.json` on `acceptance/data/selectors.html`.

**`media-batch`** (sprint 6). In: `{"query": "(min-width: 768px)"}` (a media query list). Out:
`{"360x800": false, "768x1024": true, "1440x900": true}`, evaluated in the capture's media
environment (3.1). An invalid query is `not all` (false everywhere); an empty list is true.
Table: `acceptance/data/media.json`.

**`style PAGE --bucket B`** (sprint 6). Out: `{"format": 1, "page": "...", "bucket": "360x800",
"elements": [{"id": "html/body[1]", "style": {"display": "block", ...}}]}`, one entry per
element with every cascade property of 3.3, serialized like `getComputedStyle()`.

**`font-info FONT`** (sprint 7). Out: `{"units_per_em": 1000, "num_glyphs": 230, "hhea":
{"ascender": 800, "descender": -200, "line_gap": 0}, "os2": {"typo_ascender": 800,
"typo_descender": -200, "typo_line_gap": 0, "win_ascent": 900, "win_descent": 250,
"use_typo_metrics": true}, "tables": ["OS/2", "cmap", "glyf", "head", "hhea", "hmtx", "kern",
"loca", "maxp", "name", "post"], "advances": [500, 0, 600, ...]}`. `os2` is `null` without an
OS/2 table; `tables` is sorted; `advances` has one entry per glyph.

**`font-kern FONT`** (sprint 7). Out: `{"pairs": [[left_glyph, right_glyph, value], ...]}` from
the `kern` table (version 0, format 0 subtables; when several subtables give a pair, values are
summed, and a subtable with the override bit replaces the sum). No GPOS.

**`font-batch FONT`** (sprint 7). In: `{"text": "AV", "size": 16.0}`. Out: `{"glyphs": [36, 57],
"advances": [667, 667], "kerning": [-70], "width": 20.224}`.

**`font-metrics FONT TEXT [--size PX]`** (sprint 7). The same object for one text.

The **width model** is fixed: glyph = cmap lookup of each code point (unmapped: glyph 0);
`width = (sum of advances + sum of kern values of adjacent glyph pairs) x size / units_per_em`.
No shaping, ligatures or GPOS. (Choose a bundled font whose kerning is in `kern`; see
`fonts/README.md`.)

**`linebreak-batch`** (sprint 8). In: `{"text": "Hello world"}`. Out: `{"breaks": [6, 11]}`: the
UAX #14 break opportunities as offsets in code points, increasing, the last equal to the text
length (Unicode 15.0.0, the default algorithm as in `LineBreakTest.txt`).

**`lines PAGE --bucket B`** (sprint 8). Out: `{"format": 1, "bucket": "360x800", "elements":
[{"id": "html/body[1]/p[0]", "lines": [{"y": 8.0, "height": 20.0, "runs": [{"text": "Hello",
"font": "SomeFont-Regular.ttf", "size": 16.0, "x": 8.0, "width": 38.5}]}]}]}`: the line boxes
of every element that directly contains text. `font` is a file name in the fonts folder.

**`layout PAGE --bucket B`** (sprint 9). Out:

```json
{"format": 1, "page": "/abs/path/page.html", "bucket": "360x800",
 "viewport": {"width": 360, "height": 800}, "document_height": 2410.5,
 "elements": [
   {"id": "html", "tag": "html", "box": {"x": 0, "y": 0, "width": 360, "height": 2410.5},
    "predictable": true, "reason": null, "src_start": null},
   {"id": "html/body[1]/div[3]", "tag": "div", "box": null, "predictable": false,
    "reason": "grid", "src_start": 1834}
 ]}
```

- Every element of the tree appears, in document order.
- `predictable` is true only when the engine is confident the box matches the browser.
  `predictable: false` needs a `reason` from: `grid`, `float`, `position`, `transform`,
  `multicol`, `table`, `script`, `js-sizing`, `unknown-size`, `unsupported-unit`,
  `unsupported-css`, `unsupported-font`, `writing-mode`, `iframe`, `form-control`,
  `page-refused`. Descendants of an unpredictable element are unpredictable too.
- `html` with `predictable: false` (reason `page-refused`) means the whole page is refused.
- `box` may be `null` for unpredictable elements and for elements without a box.
- `src_start`: byte offset of the element's start tag `<` in the page bytes, or `null` for an
  element without a start tag in the source (only `html`, `head`, `body`, `tbody`, `tr`,
  `colgroup` may be implied).

**`plan PAGE --bucket B`** (sprint 13). Out: the layout header plus the cut and a decision per
element:

```json
{"format": 1, "page": "/abs/path/page.html", "bucket": "360x800",
 "viewport": {"width": 360, "height": 800}, "cut": 800.0,
 "elements": [
   {"id": "html/body[1]/div[0]", "tag": "div", "decision": "inline", "reason": null,
    "src_start": 312, "placeholder": null},
   {"id": "html/body[1]/div[4]", "tag": "div", "decision": "defer", "reason": null,
    "src_start": 2040, "placeholder": {"fragment": "f0", "height": 612.0}},
   {"id": "html/body[1]/div[4]/p[0]", "tag": "p", "decision": "defer", "reason": null,
    "src_start": 2071, "placeholder": null},
   {"id": "html/body[1]/div[5]", "tag": "div", "decision": "never-defer", "reason": "grid",
    "src_start": 2900, "placeholder": null}
 ],
 "timing_ms": 412}
```

- `decision`: `inline` (sent in the first response), `defer` (sent later), or `never-defer`
  (would be below the fold but cannot be predicted, so it is sent in the first response).
- A **placeholder root** is a deferred element whose parent is not deferred. It has
  `placeholder: {"fragment": ID, "height": H}` with a unique fragment id and the border-box
  height to reserve. Its descendants are `defer` with `placeholder: null`. Nothing else has a
  placeholder.
- **Refuse to defer when unsure:** an element may be deferred only if it and all its
  descendants are `predictable: true` in `layout` and its predicted top is at or below `cut`.
- `timing_ms` is optional and ignored by comparisons.

**`first-response PAGE --bucket B [--fragment-base URL] [--loader-src URL]`** (sprint 14).
Raw bytes on stdout. Built from the page bytes by exactly these edits:

1. For every placeholder root: its **content** (the bytes after its start tag's `>` up to the
   start of its end tag, or up to where the element ends if the end tag is implied) is removed,
   and ` data-foldline="ID"` is inserted immediately before the start tag's closing `>`.
2. If anything is deferred, one style block is inserted immediately before `</head>` (or
   before the first placeholder root if there is no `</head>`):
   `<style data-foldline-style>[data-foldline="f0"]{height:612px!important;box-sizing:border-box!important;overflow:hidden!important}...</style>`
   with one rule per placeholder, heights in px with at most 3 decimals.
3. If anything is deferred, one loader is inserted immediately before `</body>` (or at the end):
   `<script data-foldline-loader data-base="/_foldline/local/" src="/static/foldline.js" defer></script>`.

Nothing else changes. Defaults: `--fragment-base /_foldline/local/`,
`--loader-src /static/foldline.js`.

**`fragments PAGE --bucket B`** (sprint 14). Out: `{"fragments": {"f0": "<p>...</p>..."}}`:
the removed content of every placeholder root, byte-exact (as UTF-8 text).

**Reassembly** (how the runner checks 1–3): remove the style block and the loader, then for
every ` data-foldline="ID"` remove the attribute and insert fragment ID right after that start
tag's `>`. The result must equal the page bytes exactly.

**`stream PAGE --bucket B`** (sprint 14). Out: `{"chunks": ["...", "...", "..."]}` (UTF-8
strings). `chunks[0] + chunks[-1]` equals the first response, split immediately before the
loader script (or at the end, with `chunks[-1] == ""`, if nothing is deferred). The middle
chunks are `<template data-foldline-fragment="ID">FRAGMENT</template>`, one per placeholder,
in the order the placeholders appear in the first response.

**`cache-plan PAGE --bucket B --cache DIR`** (sprint 15). The `plan` output plus:

```json
"cache": {"key": "3f1e...", "status": "miss",
          "deps": [{"path": "/abs/page.html", "kind": "page", "sha256": "..."},
                   {"path": "/abs/css/site.css", "kind": "stylesheet", "sha256": "..."},
                   {"path": "/abs/fonts/SomeFont-Regular.ttf", "kind": "font", "sha256": "..."}]}
```

`status` is `hit` or `miss`; `key` identifies page path + bucket + fonts folder; `deps` lists
every file the plan was computed from (absolute paths): the page, every stylesheet it links or
imports (transitively), and every font file used. Apart from `cache` and `timing_ms`, the
output equals a cold `plan` exactly. A hit is never served when any dependency changed.

**`cache-list --cache DIR`**: `{"entries": [{"key": "...", "page": "...", "bucket": "...",
"deps": [...]}]}`.

**`cache-check --cache DIR`**: `{"stale": ["key", ...], "fresh": ["key", ...]}`: an entry is
stale exactly when one of its dependencies' bytes changed (or the file is gone).

**`image-variants IMAGE --widths 360,768,1440 --out DIR`** (sprint 17). Writes resized copies
and prints `{"variants": [{"width": 360, "height": 240, "path": "/abs/DIR/a-360.png"}]}`. Widths
larger than the original are skipped (no upscaling); the aspect ratio is kept (height within
1 px). Without Pillow the command exits 3.

## 6. Metrics (the runner computes all of them itself)

Let `vh` be the bucket's viewport height. For each page and bucket:

- **Above the fold** (reference): a counted element whose fixture box has `height > 0` and
  `y < vh`.
- **Engine decision:** `defer` counts as defer; `inline` and `never-defer` count as inline. An
  element missing from the plan disagrees with the reference.
- **Fold agreement:** agreeing counted elements / counted elements, pooled over all pages, per
  bucket. Target >= 95% in every bucket.
- **False deferral:** a counted element above the fold in the reference that the plan defers
  (or omits). Target: 0 over all pages and buckets.
- **Placeholder height error:** for every placeholder root, `|placeholder height - reference
  border-box height|` (reference height 0 if the element has no box), pooled over all pages and
  buckets; median (`statistics.median`) <= 4 px and p95 (nearest rank: the value at position
  `ceil(0.95 n)` of the sorted list) <= 16 px.
- **Calculated CLS:** for every placeholder root P with reference box R and predicted height h,
  `delta = R.height - h`; if `delta != 0`, the viewport is scrolled so its top is
  `clamp(R.y, 0, max(scroll_height, vh) - vh)`; every counted element with width and height
  > 0 that is not P or inside P and whose top is >= `R.y + R.height - 0.01` moves by `delta`.
  Its rectangles before (`y - delta`) and after (`y`), clipped to the viewport, are united;
  `impact = union area / (vw x vh)`, `distance = min(|delta| / max(vw, vh), 1)`, and the swap
  scores `impact x distance`. The page's CLS is the sum over its placeholder roots. (If R is
  `null`, the swap scores `min(h / max(vw, vh), 1)`.) No 3 px threshold. Target: <= 0.01 for
  every page in every bucket.
- **Payload ratio:** `len(first response) / len(page bytes)` in the mobile bucket, for every
  **long page** (fixture `scroll_height >= 2 x 800`). Target <= 0.40 for every long page, and
  every above-the-fold element is inline with a `src_start` that points at its start tag and
  lies outside every removed range.

## 7. Harness command lines

The harness reports the same metrics; the runner checks that they agree with its own numbers.

| Command | Output |
|---|---|
| `harness/compare.py validate DIR --json` | `{"valid": true, "files": 96, "errors": [{"file": "page-id/360x800.json", "element": "html/body[1]/div[2]" or null, "message": "..."}]}`; exit 0 if valid, 1 if not |
| `harness/compare.py boxes --fixtures F --layouts L [--tolerance 0.5] --json` | `{"diffs": [{"page": "...", "bucket": "...", "element": "...", "field": "x"/"y"/"width"/"height"/"missing", "diff": 7.25 or null}]}`: only differences above the tolerance; `diff` is layout minus reference |
| `harness/compare.py fold --fixtures F --plans P --json` | `{"per_bucket": {"360x800": {"fold_agreement": 0.97, "elements": 4120, "false_deferrals": [{"page": "...", "element": "..."}], "height_error": {"median": 1.5, "p95": 9.0, "n": 212}}}}` |
| `harness/shift.py --fixtures F --plans P --json` | `{"pages": {"page-id": {"360x800": 0.0012, ...}}}` |
| `harness/payload.py --pages T --first-responses D --fixtures F --json` | `{"pages": {"page-id": {"first_bytes": 1200, "full_bytes": 9000, "ratio": 0.1333, "long_page": true}}}`; first responses are read from `D/<page-id>/360x800.html` |
| `harness/baseline.py --fixtures F --pages T --out D --json` | writes `D/<page-id>/<bucket>.json` plans that inline everything |
| `harness/benchmark.py --fixtures F --pages T --out D --json` | `{"final.fold_agreement.360x800": ..., "final.cls_max.<bucket>": ..., "final.false_deferrals": ..., "final.height_error.median": ..., "final.height_error.p95": ..., "final.payload_max": ...}` |

Plans and layouts read by the harness live at `<dir>/<page-id>/<bucket>.json`.

## 8. Adapters

Both adapters produce **exactly** the engine's first response for the page and bucket, with
their own fragment base and loader src.

- **Bucket:** taken from the request header `X-Foldline-Bucket` (one of the three names). With
  no valid bucket the response is not changed (refuse to defer when unsure).
- **Applies to:** status 200, non-streaming responses whose content type is `text/html`. JSON,
  streaming responses and responses with the header `X-Foldline: off` pass through unchanged.
- **Fragments:** the loader's `data-base` is a path served by the same app; `GET <data-base><ID>`
  (with the same bucket header) returns status 200 and the fragment's bytes.
- **Django:** `MIDDLEWARE += ["foldline.adapters.django.middleware.FoldlineMiddleware"]`,
  `INSTALLED_APPS += ["foldline.adapters.django"]`, settings
  `FOLDLINE = {"FONTS_DIR": "...", "CACHE_DIR": "..."}`. The middleware answers fragment
  requests itself; no URL configuration is needed.
- **Flask:** `Foldline(app)` or `Foldline().init_app(app)`, config `FOLDLINE_FONTS_DIR` and
  `FOLDLINE_CACHE_DIR`.

## 9. The human's files

### 9.1 `docs/decisions.md`

Only the human writes this file (Claude Code may suggest a line; the human types it). The
runner reads only lines in these two formats:

```
- ACCEPT-METRIC <check-id> <value>: <reason>
- RETAG acceptance-v<N> <commit>: <reason>
```

- `ACCEPT-METRIC S10.1 4.6: median height error of 4.6 px accepted until sprint 13 because ...`
  turns that check's FAIL into PASS while the measured value is no worse than `<value>`. It is
  refused for checks C1–C10, zero-defect checks and checks without a direction (better
  higher/lower), which includes every "0 false deferrals" style check.
- `RETAG acceptance-v2 1a2b3c4: fixtures frozen after sprint 0` records a new baseline tag;
  check C2 refuses an `acceptance-vN` tag with N > 1 that is not recorded here.

### 9.2 Results in `docs/success-criteria.md`

Everything above the line `## Results` is protected. Below it, the runner reads lines

```
- RESULT <name> <value>
```

for example `- RESULT baseline.fold_agreement.360x800 0.4123` (sprint 2) and
`- RESULT final.payload_max 0.31` (sprint 18).

## 10. Runner output

`scripts/accept.sh N` prints one line per check: `[PASS]`, `[FAIL]`, `[SKIP]` or `[INFO]`, the
id, the target and the measured value; then `REG` (a quick re-check of every prerequisite sprint, `acceptance/sprintdeps.py`),
the `[MANUAL]` checks, `report saved to harness/results/accept/...`, and last
`SPRINT N: AUTOMATED CHECKS ACCEPTED` or `SPRINT N: NOT ACCEPTED`. Exit code 0 only when
accepted.
