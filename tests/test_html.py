"""HTML tokenizer and tree builder (sprints 3-4). Unskip in the named sprint."""

import pytest

from tests.conftest import cli_batch, cli_json, write_page


@pytest.mark.skip(reason="sprint 3: HTML tokenizer")
def test_tokenizer_basic():
    out = cli_batch(["tokenize-batch", "--json"], [
        {"input": '<p class="a">hi &amp; bye</p><!--c-->', "initial_state": "Data state",
         "last_start_tag": None}])
    tokens = out[0]["output"]
    merged = []
    for t in tokens:
        if t[0] == "Character" and merged and merged[-1][0] == "Character":
            merged[-1] = ["Character", merged[-1][1] + t[1]]
        else:
            merged.append(t)
    assert merged == [["StartTag", "p", {"class": "a"}], ["Character", "hi & bye"],
                      ["EndTag", "p"], ["Comment", "c"]]


@pytest.mark.skip(reason="sprint 4: HTML tree builder")
def test_tree_builder_basic(tmp_path):
    out = cli_batch(["tree-batch", "--json"], [{"data": "<p>one<p>two", "scripting": False}])
    assert out[0]["tree"].strip().split("\n") == [
        "| <html>", "|   <head>", "|   <body>", "|     <p>", '|       "one"', "|     <p>",
        '|       "two"']
    page = write_page(tmp_path, "p.html", "<!DOCTYPE html><title>t</title><div><b>x</b></div>")
    assert cli_json("ids", page)["ids"] == [
        "html", "html/head[0]", "html/head[0]/title[0]", "html/body[1]", "html/body[1]/div[0]",
        "html/body[1]/div[0]/b[0]"]
