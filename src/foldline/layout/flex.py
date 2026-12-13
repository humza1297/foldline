"""The flexbox subset defined in docs/interfaces.md (single-line rows and
columns, grow/shrink/basis, justify-content, align-items, gap).

Implemented in sprint 11.
"""

from __future__ import annotations

from foldline.layout.box import Box


def layout_flex_container(container: Box, available_width: float) -> None:
    """Lay out the children of a flex container in place."""
    # Implemented in sprint 11.
    raise NotImplementedError("sprint 11: flexbox subset")
