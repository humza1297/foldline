"""Resized image variants per bucket width. Pillow is imported lazily so the
core imports without it.

Implemented in sprint 17.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Variant:
    """One generated image file."""

    path: Path
    width: int
    height: int
    format: str


def make_variants(image: Path, widths: list[int], out_dir: Path) -> list[Variant]:
    """Write downscaled copies of ``image``; widths above the original are skipped."""
    # Implemented in sprint 17.
    raise NotImplementedError("sprint 17: image variants")
