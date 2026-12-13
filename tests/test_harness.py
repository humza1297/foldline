"""Harness tests (sprints 1-2). Unskip in the named sprint."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from acceptance.refs import STYLE_PROPS

ROOT = Path(__file__).resolve().parent.parent


def _fixture(page="own/p", bucket="360x800"):
    style = {p: "0px" for p in STYLE_PROPS}
    w, h = (int(x) for x in bucket.split("x"))

    def el(eid, tag, box):
        return {"id": eid, "tag": tag, "box": box, "style": style if box else None}

    return {
        "format": 1, "page": page, "page_sha256": "0" * 64, "bucket": bucket,
        "viewport": {"width": w, "height": h}, "device_scale_factor": 1,
        "chromium_version": "x", "playwright_version": "x", "captured_at": "x",
        "font_config": {"mode": "fonts-dir-only", "fonts": []},
        "document": {"scroll_width": w, "scroll_height": 1500},
        "elements": [
            el("html", "html", {"x": 0, "y": 0, "width": w, "height": 1500}),
            el("html/head[0]", "head", None),
            el("html/body[1]", "body", {"x": 0, "y": 0, "width": w, "height": 1500}),
            el("html/body[1]/div[0]", "div", {"x": 0, "y": 0, "width": w, "height": 500}),
            el("html/body[1]/div[1]", "div", {"x": 0, "y": 500, "width": w, "height": 600}),
            el("html/body[1]/div[2]", "div", {"x": 0, "y": 1100, "width": w, "height": 400}),
        ],
        "layout_shift_entries": [], "lcp_entries": [],
    }


def _run(script, *args):
    return subprocess.run([sys.executable, str(ROOT / "harness" / script), *map(str, args)],
                          capture_output=True, cwd=ROOT, timeout=120)


@pytest.mark.skip(reason="sprint 1: harness fixture validation")
def test_fixture_validation(tmp_path):
    good = tmp_path / "good" / "own" / "p"
    good.mkdir(parents=True)
    (good / "360x800.json").write_text(json.dumps(_fixture()), encoding="utf-8")
    proc = _run("compare.py", "validate", tmp_path / "good", "--json")
    assert proc.returncode == 0 and json.loads(proc.stdout)["valid"] is True
    bad_fx = _fixture()
    bad_fx["elements"][3]["box"]["width"] = -5
    bad = tmp_path / "bad" / "own" / "p"
    bad.mkdir(parents=True)
    (bad / "360x800.json").write_text(json.dumps(bad_fx), encoding="utf-8")
    proc = _run("compare.py", "validate", tmp_path / "bad", "--json")
    assert proc.returncode == 1
    errors = json.loads(proc.stdout)["errors"]
    assert any(e["element"] == "html/body[1]/div[0]" for e in errors)


@pytest.mark.skip(reason="sprint 2: calculated CLS in the harness")
def test_calculated_cls(tmp_path):
    # Placeholder on div[1] (reference height 600) predicted at 550: div[2] moves 50 px.
    # Viewport top 500; union of before/after rects of div[2] = 360 x 250 px.
    # impact = 90000 / 288000 = 0.3125; distance = 50 / 800; CLS = 0.01953125.
    fx = _fixture()
    (tmp_path / "fx" / "own" / "p").mkdir(parents=True)
    (tmp_path / "fx" / "own" / "p" / "360x800.json").write_text(json.dumps(fx), "utf-8")
    plan = {"format": 1, "page": "own/p", "bucket": "360x800", "viewport": fx["viewport"],
            "cut": 800.0, "elements": [
                {"id": e["id"], "tag": e["tag"], "decision": "inline", "reason": None,
                 "src_start": None, "placeholder": None} for e in fx["elements"]]}
    plan["elements"][4].update(decision="defer", placeholder={"fragment": "f0", "height": 550})
    plan["elements"][5].update(decision="defer", placeholder={"fragment": "f1", "height": 400})
    (tmp_path / "pl" / "own" / "p").mkdir(parents=True)
    (tmp_path / "pl" / "own" / "p" / "360x800.json").write_text(json.dumps(plan), "utf-8")
    proc = _run("shift.py", "--fixtures", tmp_path / "fx", "--plans", tmp_path / "pl", "--json")
    assert proc.returncode == 0
    assert abs(json.loads(proc.stdout)["pages"]["own/p"]["360x800"] - 0.01953125) < 1e-9
