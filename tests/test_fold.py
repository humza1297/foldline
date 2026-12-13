"""Fold planner, placeholders and streaming (sprints 13-14). Unskip in the named sprint."""

import pytest

from acceptance.metrics import reassemble
from tests.conftest import cli, cli_json, write_page

PAGE = ("<!DOCTYPE html><html><head><title>t</title></head><body style='margin:0'>"
        "<div style='height:500px'>top</div><div style='height:600px'><p>middle</p></div>"
        "<div style='height:400px'><p>bottom</p></div></body></html>")


@pytest.mark.skip(reason="sprint 13: fold planner")
def test_fold_planner(tmp_path, fonts_dir):
    page = write_page(tmp_path, "p.html", PAGE)
    plan = cli_json("plan", page, "--fonts", fonts_dir, "--bucket", "360x800")
    els = {e["id"]: e for e in plan["elements"]}
    assert els["html/body[1]/div[0]"]["decision"] == "inline"
    assert els["html/body[1]/div[1]"]["decision"] == "inline"  # starts at 500 < 800
    bottom = els["html/body[1]/div[2]"]
    assert bottom["decision"] == "defer" and bottom["placeholder"]["height"] == 400.0
    assert els["html/body[1]/div[2]/p[0]"]["placeholder"] is None


@pytest.mark.skip(reason="sprint 14: first response, fragments and streaming")
def test_streaming(tmp_path, fonts_dir):
    page = write_page(tmp_path, "p.html", PAGE)
    args = [page, "--fonts", fonts_dir, "--bucket", "360x800"]
    first = cli("first-response", *args).stdout
    frags = {k: v.encode() for k, v in cli_json("fragments", *args)["fragments"].items()}
    rebuilt, _, errors = reassemble(first, frags)
    assert not errors and rebuilt == page.read_bytes()
    assert len(first) < len(page.read_bytes())
