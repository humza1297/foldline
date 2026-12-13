"""A stand-in for 'harness/compare.py fold' used by the runner's self-tests. Not the harness.

Mode from FOLDLINE_STANDIN_MODE: good (computes with acceptance.metrics) or broken (reports a
fold agreement and a height-error median that are slightly off).

PROTECTED FILE.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from acceptance.core import BUCKETS  # noqa: E402
from acceptance.metrics import fold_stats, median, p95, placeholder_errors  # noqa: E402
from acceptance.refs import load_fixture  # noqa: E402


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["fold"])
    ap.add_argument("--fixtures", required=True)
    ap.add_argument("--plans", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    broken = os.environ.get("FOLDLINE_STANDIN_MODE") == "broken"
    plans = Path(args.plans)
    per = {b: {"agree": 0, "total": 0, "fd": [], "errs": []} for b in BUCKETS}
    for path in sorted(plans.rglob("*.json")):
        bucket = path.stem
        page_id = path.parent.relative_to(plans).as_posix()
        fx = load_fixture(Path(args.fixtures), page_id, bucket)
        plan = json.loads(path.read_text("utf-8"))
        s = fold_stats(fx, plan)
        per[bucket]["agree"] += s["agree"]
        per[bucket]["total"] += s["total"]
        per[bucket]["fd"] += [{"page": page_id, "element": e} for e in s["false_deferrals"]]
        per[bucket]["errs"] += [e for _, e in placeholder_errors(fx, plan)]
    out = {}
    for b, v in per.items():
        agree = v["agree"] / v["total"] if v["total"] else 0.0
        out[b] = {"fold_agreement": agree + (0.01 if broken else 0.0), "elements": v["total"],
                  "false_deferrals": v["fd"],
                  "height_error": {"median": median(v["errs"]) + (0.5 if broken else 0.0),
                                   "p95": p95(v["errs"]), "n": len(v["errs"])}}
    print(json.dumps({"per_bucket": out}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
