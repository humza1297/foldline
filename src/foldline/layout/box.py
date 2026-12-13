"""Layout boxes and the per-page layout result.

Implemented in sprint 9.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from foldline.html.tree import Element


@dataclass
class Rect:
    """A border box in CSS px, document coordinates."""

    x: float
    y: float
    width: float
    height: float


@dataclass
class Box:
    """The layout result for one element."""

    element: Element
    rect: Rect | None
    predictable: bool = True
    reason: str | None = None  # one of layout.unsupported.REASONS when not predictable
    children: list[Box] = field(default_factory=list)


@dataclass
class LayoutResult:
    """All boxes of a page for one bucket."""

    bucket: str
    boxes: list[Box]
    document_height: float
