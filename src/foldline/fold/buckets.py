"""Viewport buckets. The three buckets are fixed by docs/interfaces.md.

Implemented in sprint 6 (needed by media queries).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Bucket:
    """A viewport bucket in CSS px."""

    width: int
    height: int

    @property
    def name(self) -> str:
        return f"{self.width}x{self.height}"


BUCKETS: tuple[Bucket, ...] = (Bucket(360, 800), Bucket(768, 1024), Bucket(1440, 900))


def parse_bucket(name: str) -> Bucket:
    """Return the bucket named like ``360x800``; ValueError if it is not one of BUCKETS."""
    # Implemented in sprint 6.
    raise NotImplementedError("sprint 6: buckets")
