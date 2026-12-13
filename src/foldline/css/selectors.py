"""Selector parsing and matching (the subset listed in docs/interfaces.md).

Implemented in sprint 5.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from foldline.html.tree import Document, Element


@dataclass
class Selector:
    """One complex selector from a selector list."""

    text: str
    parts: list[object] = field(default_factory=list)


def parse_selector_list(text: str) -> list[Selector]:
    """Parse a comma-separated selector list. Raises ValueError when invalid."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: selector parser")


def matches(selector: Selector, element: Element) -> bool:
    """Return True if ``element`` matches ``selector``."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: selector matching")


def select(document: Document, text: str) -> list[Element]:
    """Return the elements matching selector list ``text`` in document order."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: selector matching")
