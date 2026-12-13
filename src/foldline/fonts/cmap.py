"""The cmap table: code point to glyph id (formats 4 and 12 at least).

Implemented in sprint 7.
"""

from __future__ import annotations


def parse_cmap(data: bytes) -> dict[int, int]:
    """Return the best Unicode mapping in the table as {code point: glyph id}."""
    # Implemented in sprint 7.
    raise NotImplementedError("sprint 7: cmap")
