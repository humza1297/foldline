"""Dependencies of a cached result: page/template, stylesheets, fonts, images.

Implemented in sprint 15.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Dependency:
    """A file a result depends on, with its content hash."""

    kind: str  # "page", "stylesheet", "font" or "image"
    path: str
    sha256: str


def collect_dependencies(page_path: Path, fonts_dir: Path) -> list[Dependency]:
    """Every file whose change can change the page's plan."""
    # Implemented in sprint 15.
    raise NotImplementedError("sprint 15: dependency tracking")
