"""The sfnt container: table directory and raw table access.

Implemented in sprint 7.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TableRecord:
    """One entry of the table directory."""

    tag: str
    checksum: int
    offset: int
    length: int


class SfntFont:
    """A parsed font file. Raises ValueError for anything it cannot read."""

    def __init__(self, data: bytes) -> None:
        # Implemented in sprint 7.
        raise NotImplementedError("sprint 7: sfnt table directory")

    @property
    def tables(self) -> dict[str, TableRecord]:
        """Table records by tag."""
        raise NotImplementedError("sprint 7: sfnt table directory")

    def table(self, tag: str) -> bytes | None:
        """Raw bytes of table ``tag`` or None if absent."""
        raise NotImplementedError("sprint 7: sfnt table directory")
