"""Block, inline and flex layout and the unsupported-feature detector (sprints 9-12)."""

import pytest

from tests.conftest import cli_json, write_page


def boxes(page, fonts_dir, bucket="360x800"):
    out = cli_json("layout", page, "--fonts", fonts_dir, "--bucket", bucket)
    return {e["id"]: e for e in out["elements"]}


@pytest.mark.skip(reason="sprint 9: block layout")
def test_block_layout(tmp_path, fonts_dir):
    page = write_page(tmp_path, "p.html", (
        "<!DOCTYPE html><body style='margin:0'><div style='height:100px'></div>"
        "<div style='height:50px;margin:10px 20px;padding:5px;border:1px solid'></div></body>"))
    els = boxes(page, fonts_dir)
    second = els["html/body[1]/div[1]"]
    assert second["predictable"] is True
    assert second["box"] == {"x": 20.0, "y": 110.0, "width": 320.0, "height": 62.0}


@pytest.mark.skip(reason="sprint 10: inline layout and text wrapping")
def test_inline_layout(tmp_path, fonts_dir):
    # Every letter is 600 units, space 250; at 10px: 'AAAA' = 24px, ' ' = 2.5px.
    # 'AAAA AAAA AAAA' in a 55px box: two words per line = 50.5px -> 2 lines x 20px.
    page = write_page(tmp_path, "p.html", (
        "<!DOCTYPE html><body style='margin:0'><p style='margin:0;width:55px;"
        "font-size:10px;line-height:20px'>AAAA AAAA AAAA</p></body>"))
    p = boxes(page, fonts_dir)["html/body[1]/p[0]"]
    assert p["predictable"] is True and p["box"]["height"] == 40.0


@pytest.mark.skip(reason="sprint 11: flexbox subset")
def test_flex_layout(tmp_path, fonts_dir):
    page = write_page(tmp_path, "p.html", (
        "<!DOCTYPE html><body style='margin:0'><div style='display:flex;width:300px'>"
        "<div style='flex:1;height:10px'></div><div style='flex:2;height:30px'></div>"
        "</div></body>"))
    els = boxes(page, fonts_dir)
    a, b = els["html/body[1]/div[0]/div[0]"], els["html/body[1]/div[0]/div[1]"]
    assert (a["box"]["width"], b["box"]["x"], b["box"]["width"]) == (100.0, 100.0, 200.0)
    assert a["box"]["height"] == 30.0  # align-items: stretch


@pytest.mark.skip(reason="sprint 12: unsupported-feature detector")
def test_unsupported_detector(tmp_path, fonts_dir):
    page = write_page(tmp_path, "p.html", (
        "<!DOCTYPE html><body><div style='display:grid'><p>x</p></div>"
        "<div style='float:left'>y</div><div>z</div></body>"))
    els = boxes(page, fonts_dir)
    assert els["html/body[1]/div[0]"]["predictable"] is False
    assert els["html/body[1]/div[0]"]["reason"] == "grid"
    assert els["html/body[1]/div[0]/p[0]"]["predictable"] is False
    assert els["html/body[1]/div[1]"]["reason"] == "float"
