"""On-disk cache store.

Implemented in sprint 15.
"""

from __future__ import annotations

from pathlib import Path

from foldline.cache.deps import Dependency


class CacheStore:
    """A directory of cached plans keyed by page, bucket and options."""

    def __init__(self, directory: Path) -> None:
        # Implemented in sprint 15.
        raise NotImplementedError("sprint 15: cache store")

    def get(self, key: str) -> bytes | None:
        raise NotImplementedError("sprint 15: cache store")

    def put(self, key: str, value: bytes, deps: list[Dependency]) -> None:
        raise NotImplementedError("sprint 15: cache store")

    def entries(self) -> dict[str, list[Dependency]]:
        raise NotImplementedError("sprint 15: cache store")
