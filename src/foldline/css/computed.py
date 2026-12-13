"""Computed values and inheritance for the properties layout needs.

``CASCADE_PROPERTIES`` is the list compared against the Chromium fixtures
(docs/interfaces.md, "Computed style"). Values are serialized the way
getComputedStyle does.

Implemented in sprint 6.
"""

from __future__ import annotations

from pathlib import Path

from foldline.css.media import MediaEnvironment
from foldline.html.tree import Document, Element

CASCADE_PROPERTIES: tuple[str, ...] = (
    "display", "position", "float", "clear", "box-sizing", "visibility",
    "font-family", "font-size", "font-weight", "font-style", "line-height",
    "white-space", "text-align", "text-transform", "letter-spacing", "word-spacing",
    "overflow-x", "overflow-y",
    "flex-direction", "flex-wrap", "justify-content", "align-items", "align-self",
    "flex-grow", "flex-shrink", "flex-basis",
    "border-top-width", "border-right-width", "border-bottom-width", "border-left-width",
    "border-top-style", "border-right-style", "border-bottom-style", "border-left-style",
)


def compute_styles(
    document: Document, page_path: Path, env: MediaEnvironment
) -> dict[Element, dict[str, str]]:
    """Return serialized computed values of CASCADE_PROPERTIES for every element."""
    # Implemented in sprint 6.
    raise NotImplementedError("sprint 6: computed values")
