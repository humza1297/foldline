# The acceptance runner (protected)

`scripts/accept.sh N` decides whether the automated part of sprint N is done. Its last line is
either `SPRINT N: AUTOMATED CHECKS ACCEPTED` or `SPRINT N: NOT ACCEPTED`.

## Why it can be trusted

1. **Written first.** The runner, its reference tables and its self-tests were written before
   any engine code, and are protected: check C2 compares them byte for byte with the annotated
   tag `acceptance-v1` (or the newest later `acceptance-vN` merged into the branch, which the
   human recorded in `docs/decisions.md`). `scripts/accept.sh` even runs the runner **as stored in that tag**, so
   an edited working copy of the runner is never the one that judges.
2. **Contract only.** It talks to foldline only through the command line and file formats in
   `docs/interfaces.md`, as a separate process. It imports nothing from `src/foldline`.
3. **Independent references only.** Frozen Chromium fixtures, hand-computed golden pages, the
   packed html5lib-tests, css-parsing-tests and Unicode files, its own hand-checked tables
   (`data/`), and values it computes itself (for example font widths read with its own
   struct-based reader, `fontread.py`).
4. **Recomputes every metric.** Fold agreement, false deferrals, height error, calculated CLS,
   payload ratio and first-response reassembly are computed in `metrics.py`. It never takes the
   harness's, the engine's tests', or any log's word for a number; where the harness reports a
   number, the runner checks that the harness agrees with its own.
5. **Inputs that cannot be tuned.** Robustness checks use generated inputs (mutated HTML, CSS,
   fixtures and fonts, random text). For zero-defect checks the random seed is derived from the
   current commit, so the inputs change with every commit and cannot be prepared for.
6. **Fail-safe.** A crash, a timeout, a missing command, an exit code 4 ("not implemented"), a
   missing reference or a malformed answer is a FAIL, never a skip.
7. **Regressions.** Sprints may run in parallel (`sprintdeps.py`, `docs/sprints.md`). Sprint N
   requires each sprint it directly needs to be tagged `sprint-K` **and merged into the commit
   being judged**, and re-runs the automated checks of all its prerequisites (scaled down,
   except the success criteria, which always run at full size). Everything is re-checked
   together at the joins (sprints 9, 13, 18).
8. **Every-sprint hygiene (C1–C10).** Python 3.12; protected files unchanged; no forbidden
   imports (AST scan) and no django/flask outside the adapters; the core imports with the
   standard library only; `foldline.js` under 2048 bytes; ruff; pytest; no test skipped for
   this sprint or a prerequisite; the scaffold's tests still exist and pass once their sprint is
   done
   (`required_tests.txt`); the work is committed.
9. **Self-tested.** `tests/test_acceptance.py` shows that each kind of check passes a correct
   stand-in engine (`standin_engine.py`) or harness (`standin_harness.py`) and fails a broken
   one, on small synthetic data; plus hand-worked metric examples and a tamper test of C2.
10. **Human decisions are explicit.** Only two line formats in `docs/decisions.md` can change a
    verdict, and never for zero-defect or C checks.

## Files

| File | Role |
|---|---|
| `accept.py` | entry point: `accept.py N`, `accept.py list [N]`, and the `try-*` helpers |
| `core.py` | results, check registry, engine driver, context, git helpers, decisions |
| `checks_common.py` | C1–C10 |
| `checks_early.py`, `checks_late.py` | per-sprint checks S0–S19 and manual checks M… |
| `refs.py` | manifest, fixture, golden and engine-output validators |
| `metrics.py` | the metric definitions of `docs/interfaces.md` section 6 |
| `suites.py` | readers for the packed test suites |
| `fontread.py`, `synthfont.py` | independent font reader; tiny font builder for tests |
| `gen.py` | seeded input generators |
| `helpers.py`, `tools.py` | shared helpers; overlays for the `try_*` scripts |
| `data/` | hand-checked tables: specificity, selectors (checked against Chrome's `querySelectorAll`), media queries |
| `sprintdeps.py` | which sprints each sprint needs; the order the runner enforces |
| `protected.txt` | the list of protected files |
| `required_tests.txt` | scaffold tests that must keep existing and pass from their sprint |
| `standin_engine.py`, `standin_harness.py` | stand-ins used only by the self-tests |

Reports are saved under `harness/results/accept/` (git-ignored).
