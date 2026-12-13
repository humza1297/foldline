"""foldline.js must stay under 2 KB (also checked by the acceptance runner, C5)."""

from pathlib import Path

JS = Path(__file__).resolve().parent.parent / "src" / "foldline" / "static" / "foldline.js"


def test_foldline_js_under_2kb():
    assert JS.is_file()
    assert JS.stat().st_size < 2048
