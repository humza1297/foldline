"""Inline layout: line boxes, text runs, line-height, inline-block and
replaced elements with known sizes.

Implemented in sprint 10.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TextRun:
    """A run of text in one font on one line."""

    text: str
    font: str
    size: float
    width: float


@dataclass
class LineBox:
    """One line of an inline formatting context."""

    runs: list[TextRun]
    width: float
    height: float


def layout_inline_content(items: list[object], available_width: float) -> list[LineBox]:
    """Break inline content into line boxes."""
    # Implemented in sprint 10.
    raise NotImplementedError("sprint 10: inline layout")
