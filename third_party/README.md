# third_party/

Reference data packed as plain files (no libraries), so the acceptance runner can judge the
engine offline. The engine never imports anything from here; the runner reads these files and
compares the engine's answers with them. `SHA256SUMS` lists every packed file (check with
`cd third_party && sha256sum -c SHA256SUMS`).

| Data | Version | Source | sha256 | License | Used in |
|---|---|---|---|---|---|
| html5lib-tests: `tokenizer/*.test`, `tree-construction/*.dat`, `LICENSE`, `AUTHORS.rst` | commit `9329e64694e7835d0dcff9811e22856ef6ad16f9` | https://github.com/html5lib/html5lib-tests | archive `37d2a0619856234e0631cfb08cf77f32420cba07ad4f3b3871ea991126cc5b57`; files in `SHA256SUMS` | MIT | sprints 3, 4 |
| css-parsing-tests: `*.json`, `LICENSE`, `README.rst` | commit `203ce36bffd617db7f118c551e32794561fb273d` | https://github.com/CourtBouillon/css-parsing-tests (formerly SimonSapin/css-parsing-tests) | archive `54592ac53f24afd4fe3dab113b5d04a84fc524975419ca0ef7eeededd66e6144`; files in `SHA256SUMS` | CC0 1.0 | sprint 5 |
| Unicode `LineBreak.txt` | 15.0.0 | https://www.unicode.org/Public/15.0.0/ucd/LineBreak.txt | `012bca868e2c4e59a5a10a7546baf0c6fb1b2ef458c277f054915c8a49d292bf` | Unicode License V3 (`unicode-15.0.0/LICENSE.txt`) | sprint 8 |
| Unicode `LineBreakTest.txt` | 15.0.0 | https://www.unicode.org/Public/15.0.0/ucd/auxiliary/LineBreakTest.txt | `371bde4052aa593b108684ae292d8ea2dbb93c19990e0cdf416fa7239557aac3` | Unicode License V3 | sprint 8 |
| Unicode `LICENSE.txt` | 2023 | https://www.unicode.org/license.txt | `e7a93b009565cfce55919a381437ac4db883e9da2126fa28b91d12732bc53d96` | — | — |

Notes:

- **Unicode 15.0.0** is the version Python 3.12's `unicodedata` reports
  (`unicodedata.unidata_version`), the reference interpreter.
- **html5lib-tests is pinned to an older commit on purpose.** In 2026 upstream moved the
  tree-construction tests to the web-platform-tests project and changed the tokenizer format
  (processing-instruction tokens). Commit `9329e64` is the last one with both the tokenizer and
  tree-construction tests in the format the runner reads. The `tree-construction/scripted/`
  folder is packed but not used.
- **Agreed subsets** (what the runner checks): all tokenizer tests (7032 test x initial-state
  cases); tree-construction tests without `#document-fragment` and without `#script-on`
  (1592 cases); css-parsing-tests files `component_value_list`, `one_component_value`,
  `declaration_list`, `blocks_contents`, `one_declaration`, `one_rule`, `rule_list`,
  `stylesheet` and `An+B` (277 cases); the color files and `stylesheet_bytes` are excluded
  (colors are not needed for layout; the engine reads pages as UTF-8); all 7654
  `LineBreakTest.txt` cases.
