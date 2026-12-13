"""Shared helpers for the tests. Engine tests go through the command line in
docs/interfaces.md, so they keep working however the code inside is organised."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"


def cli(*args: str, stdin: bytes = b"") -> subprocess.CompletedProcess:
    """Run ``python -m foldline.cli ARGS`` and return the finished process."""
    env = dict(os.environ, PYTHONPATH=str(SRC), PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    return subprocess.run([sys.executable, "-m", "foldline.cli", *map(str, args)],
                          input=stdin, capture_output=True, env=env, cwd=ROOT, timeout=300)


def cli_json(*args: str, stdin: bytes = b""):
    proc = cli(*args, stdin=stdin)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    return json.loads(proc.stdout.decode("utf-8"))


def cli_batch(args: list[str], items: list) -> list:
    payload = "".join(json.dumps(i) + "\n" for i in items).encode()
    proc = cli(*args, stdin=payload)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    return [json.loads(line) for line in proc.stdout.decode("utf-8").splitlines() if line.strip()]


@pytest.fixture
def fonts_dir(tmp_path: Path) -> Path:
    """A folder with one small synthetic TrueType font (see acceptance/synthfont.py).

    Glyph 0 is .notdef (500 units); space is 250; every ASCII letter and digit is 600;
    'A' followed by 'V' kerns by -80. units_per_em is 1000.
    """
    from acceptance.synthfont import build_font

    chars = [" "] + [chr(c) for c in range(0x30, 0x3A)] + [chr(c) for c in range(0x41, 0x5B)] + [
        chr(c) for c in range(0x61, 0x7B)]
    mapping = {ord(ch): i + 1 for i, ch in enumerate(chars)}
    advances = [500] + [250 if ch == " " else 600 for ch in chars]
    kern = {(mapping[ord("A")], mapping[ord("V")]): -80}
    d = tmp_path / "fonts"
    d.mkdir()
    (d / "Synth-Regular.ttf").write_bytes(build_font(mapping, advances, kern))
    return d


def write_page(folder: Path, name: str, html: str) -> Path:
    path = folder / name
    path.write_text(html, encoding="utf-8")
    return path
