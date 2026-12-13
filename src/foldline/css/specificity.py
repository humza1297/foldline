"""Selector specificity (Selectors Level 4), as an (a, b, c) triple.

Implemented in sprint 5.
"""

from __future__ import annotations

from foldline.css.selectors import Selector


def specificity(selector: Selector) -> tuple[int, int, int]:
    """Return the specificity of one complex selector."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: specificity")


def specificity_of(text: str) -> tuple[int, int, int]:
    """Parse ``text`` (one complex selector) and return its specificity."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: specificity")
