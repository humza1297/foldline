"""Line breaking (sprint 8). Unskip in sprint 8."""

import pytest

from tests.conftest import cli_batch


@pytest.mark.skip(reason="sprint 8: UAX #14 line breaking")
def test_line_breaking():
    out = cli_batch(["linebreak-batch", "--json"],
                    [{"text": "Hello world"}, {"text": "a\nb"}, {"text": "x"}])
    assert [o["breaks"] for o in out] == [[6, 11], [2, 3], [1]]
