"""Stylesheet collection and the cascade: origin, importance, specificity and order.

Implemented in sprint 6.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from foldline.css.media import MediaEnvironment
from foldline.html.tree import Document, Element


@dataclass
class Stylesheet:
    """A parsed stylesheet and where it came from (for cache dependencies)."""

    origin: str  # "user-agent", "author"
    path: Path | None
    media: str = "all"
    rules: list[object] = field(default_factory=list)


def collect_stylesheets(document: Document, page_path: Path) -> list[Stylesheet]:
    """Find <style>, <link rel=stylesheet> and @import sheets for a page."""
    # Implemented in sprint 6.
    raise NotImplementedError("sprint 6: stylesheet collection")


def cascade(
    document: Document, sheets: list[Stylesheet], env: MediaEnvironment
) -> dict[Element, dict[str, str]]:
    """Return the cascaded (specified) declarations per element."""
    # Implemented in sprint 6.
    raise NotImplementedError("sprint 6: cascade")
