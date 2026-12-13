"""Exact invalidation: an entry is stale if and only if one of its dependencies changed.

Implemented in sprint 15.
"""

from __future__ import annotations

from foldline.cache.store import CacheStore


def stale_entries(store: CacheStore) -> list[str]:
    """Keys whose recorded dependency hashes no longer match the files."""
    # Implemented in sprint 15.
    raise NotImplementedError("sprint 15: invalidation")


def invalidate(store: CacheStore, changed_paths: list[str]) -> list[str]:
    """Drop entries depending on any changed path; return their keys."""
    # Implemented in sprint 15.
    raise NotImplementedError("sprint 15: invalidation")
