"""CSS parser, selectors, cascade and media queries (sprints 5-6). Unskip in the named sprint."""

import pytest

from tests.conftest import cli_batch, cli_json, write_page


@pytest.mark.skip(reason="sprint 5: CSS parser and specificity")
def test_parser_and_specificity():
    spec = cli_batch(["specificity-batch", "--json"],
                     [{"selector": "#a .b p"}, {"selector": ":where(#a) p"}])
    assert [s["specificity"] for s in spec] == [[1, 1, 1], [0, 0, 1]]
    out = cli_batch(["css-batch", "--mode", "one_declaration", "--json"],
                    [{"input": "color: red !important"}])
    # css-parsing-tests keeps the whitespace around the value (see one_declaration.json)
    assert out[0]["output"] == ["declaration", "color", [" ", ["ident", "red"], " "], True]


@pytest.mark.skip(reason="sprint 6: cascade, computed values and media queries")
def test_cascade_and_media(tmp_path, fonts_dir):
    media = cli_batch(["media-batch", "--json"], [{"query": "(min-width: 768px)"}])
    assert media[0] == {"360x800": False, "768x1024": True, "1440x900": True}
    page = write_page(tmp_path, "p.html", (
        "<!DOCTYPE html><style>p{font-size:20px} #x{font-size:30px}"
        "@media (min-width:768px){p{font-size:12px}}</style><body><p>a</p><p id=x>b</p>"))
    for bucket, first in (("360x800", "20px"), ("1440x900", "12px")):
        out = cli_json("style", page, "--fonts", fonts_dir, "--bucket", bucket)
        styles = {e["id"]: e["style"] for e in out["elements"]}
        assert styles["html/body[1]/p[0]"]["font-size"] == first
        assert styles["html/body[1]/p[1]"]["font-size"] == "30px"
        assert styles["html/body[1]/p[0]"]["display"] == "block"
