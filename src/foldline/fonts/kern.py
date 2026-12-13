"""The legacy kern table (version 0, format 0 subtables).

Implemented in sprint 7.
"""

from __future__ import annotations


def parse_kern(data: bytes) -> dict[tuple[int, int], int]:
    """Return horizontal kerning pairs as {(left glyph, right glyph): value}."""
    # Implemented in sprint 7.
    raise NotImplementedError("sprint 7: kern")
