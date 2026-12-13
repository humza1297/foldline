"""Font reader (sprint 7). Unskip in sprint 7."""

import pytest

from acceptance.fontread import read_font
from tests.conftest import cli_json


@pytest.mark.skip(reason="sprint 7: font reader (sfnt, cmap, hmtx, kern)")
def test_font_reader(fonts_dir):
    font = next(fonts_dir.glob("*.ttf"))
    ref = read_font(font.read_bytes())
    info = cli_json("font-info", font)
    assert info["units_per_em"] == 1000 and info["advances"] == ref.advances
    out = cli_json("font-metrics", font, "AVA", "--size", "10")
    # A, V, A = 600 each; A-V kerns -80: (1800 - 80) * 10 / 1000 = 17.2 px
    assert out["kerning"] == [-80, 0]
    assert abs(out["width"] - 17.2) < 1e-9
