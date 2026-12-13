# Success criteria (protected above "## Results")

**Reference.** Frozen Chromium fixtures, captured before the offline sprints (Sprint 0) with
`tools/capture_fixtures.py`, plus hand-computed golden pages (`references/golden/`).

**Test set.** 30+ pages from my own pages, the Django admin and permissively licensed template
sites (`testpages/manifest.json` records the license of every page).

**Targets.** Every number is defined precisely in `docs/interfaces.md` section 6.

1. Fold decisions agree with the reference for **≥95%** of elements (in every bucket).
2. **Zero false deferrals:** no element that was above the fold is ever deferred.
3. Placeholder height error **≤4 px median, ≤16 px p95**.
4. Calculated CLS **≤0.01** in every bucket (from predicted vs reference heights), for every page.
5. Mobile bucket: the first response contains all above-the-fold content in **≤40%** of the full
   page's bytes (measured on long pages, at least two viewports tall).

All targets are checked by the harness on every run, and recomputed independently by the
acceptance runner: checks S13.1–S13.4 (criteria 1–4), S14.1–S14.2 (criterion 5) and
S18.1–S18.5 (all five on every page); from the sprint that introduces them they stay enforced in
every later sprint through the regression check.

## Results

None yet. The runner reads lines of the form `- RESULT <name> <value>` below this heading
(baseline numbers in sprint 2, the final scorecard in sprint 18).
