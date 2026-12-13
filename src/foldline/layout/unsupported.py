"""Unsupported-feature detection: anything the engine cannot predict reliably
is marked ``predictable = False`` with a reason, and is never deferred.

Implemented in sprint 12.
"""

from __future__ import annotations

from foldline.html.tree import Element

# Reason vocabulary (docs/interfaces.md). Extend only through a protected change.
REASONS: tuple[str, ...] = (
    "grid", "float", "position", "transform", "multicol", "table", "script",
    "js-sizing", "unknown-size", "unsupported-unit", "unsupported-css",
    "unsupported-font", "writing-mode", "iframe", "form-control", "page-refused",
)


def detect(element: Element, style: dict[str, str]) -> str | None:
    """Return a reason from REASONS if the element cannot be predicted, else None."""
    # Implemented in sprint 12.
    raise NotImplementedError("sprint 12: unsupported-feature detector")
