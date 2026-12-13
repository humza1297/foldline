"""The hhea and hmtx tables: horizontal metrics.

Implemented in sprint 7.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HorizontalHeader:
    """Fields of hhea that layout needs."""

    ascender: int
    descender: int
    line_gap: int
    number_of_hmetrics: int


def parse_hhea(data: bytes) -> HorizontalHeader:
    """Parse the hhea table."""
    # Implemented in sprint 7.
    raise NotImplementedError("sprint 7: hhea")


def parse_hmtx(data: bytes, number_of_hmetrics: int, num_glyphs: int) -> list[int]:
    """Return the advance width (font units) of every glyph."""
    # Implemented in sprint 7.
    raise NotImplementedError("sprint 7: hmtx")
