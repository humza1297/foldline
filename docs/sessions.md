# Sessions plan (the original nine phases)

The project was first planned as nine Claude Code sessions plus a preparation step. The work is
now done in 20 sprints (`docs/sprints.md`), each with one measurable milestone. This table maps
each phase to its sprints.

| Phase | Content | Sprints |
|---|---|---|
| 0 | (Before the sessions, online) Capture Chromium fixtures; prepare test pages and font | 0 |
| 1 | Reference harness: load fixtures, compare boxes, fold agreement, height error, calculated shift, byte counts; baseline numbers | 1, 2 |
| 2 | HTML tokenizer and tree builder | 3, 4 |
| 3 | CSS parser, cascade, specificity, per-bucket media queries | 5, 6 |
| 4 | Font reader (cmap, hmtx, kern) and line breaking | 7, 8 |
| 5 | Block and inline layout; measured against golden pages, then fixtures | 9, 10 |
| 6 | Flexbox subset and unsupported-feature detector (fallback: never defer) | 11, 12 |
| 7 | Fold planner: cut per bucket, refuse-to-defer rule, height-reserving placeholders, streaming, deferred fragments | 13, 14 |
| 8 | Dependency-aware cache with exact invalidation on template/stylesheet/font change | 15 |
| 9 | Django and Flask adapters, image variants, full benchmark, local wheel build (no publishing) | 16, 17, 18, 19 |

Python packages are pinned in `requirements/` and come from the machine's pip mirror; the font is added in Sprint 0.
