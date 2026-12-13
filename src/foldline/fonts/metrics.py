"""Font metrics used by line breaking and inline layout.

Width model (docs/interfaces.md): sum of advances plus kern-table pairs,
scaled by size / unitsPerEm. No shaping, ligatures or GPOS.

Implemented in sprint 7.
"""

from __future__ import annotations

from pathlib import Path


class FontMetrics:
    """Metrics of one font file."""

    def __init__(self, path: Path) -> None:
        # Implemented in sprint 7.
        raise NotImplementedError("sprint 7: font metrics")

    @property
    def units_per_em(self) -> int:
        raise NotImplementedError("sprint 7: font metrics")

    def glyph_id(self, code_point: int) -> int:
        """Glyph id for a code point; 0 (.notdef) when unmapped."""
        raise NotImplementedError("sprint 7: font metrics")

    def advance(self, glyph_id: int) -> int:
        """Advance width in font units."""
        raise NotImplementedError("sprint 7: font metrics")

    def kerning(self, left: int, right: int) -> int:
        """Kerning between two glyphs in font units (0 when none)."""
        raise NotImplementedError("sprint 7: font metrics")

    def text_width(self, text: str, size_px: float) -> float:
        """Width of ``text`` in CSS px at ``size_px``."""
        raise NotImplementedError("sprint 7: font metrics")
