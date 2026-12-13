"""Dependency-aware cache (sprint 15). Unskip in sprint 15."""

import pytest

from tests.conftest import cli_json, write_page


@pytest.mark.skip(reason="sprint 15: dependency-aware cache")
def test_invalidation(tmp_path, fonts_dir):
    (tmp_path / "a.css").write_text("p{margin:0}", encoding="utf-8")
    page = write_page(tmp_path, "p.html",
                      "<!DOCTYPE html><link rel=stylesheet href=a.css><p>x</p>")
    cache = tmp_path / "cache"
    args = ["cache-plan", page, "--fonts", fonts_dir, "--bucket", "360x800", "--cache", cache]
    assert cli_json(*args)["cache"]["status"] == "miss"
    assert cli_json(*args)["cache"]["status"] == "hit"
    (tmp_path / "a.css").write_text("p{margin:10px}", encoding="utf-8")
    check = cli_json("cache-check", "--cache", cache)
    assert len(check["stale"]) == 1 and check["fresh"] == []
    assert cli_json(*args)["cache"]["status"] == "miss"
