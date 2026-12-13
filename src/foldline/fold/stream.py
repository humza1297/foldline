"""First response, deferred fragments and streamed chunks (byte-exact splicing).

Implemented in sprint 14.
"""

from __future__ import annotations

from collections.abc import Iterator

from foldline.fold.planner import Plan


def first_response(
    source: bytes, plan: Plan, fragment_base: str, loader_src: str
) -> bytes:
    """The first response: source with deferred content removed and placeholders marked."""
    # Implemented in sprint 14.
    raise NotImplementedError("sprint 14: first response")


def fragments(source: bytes, plan: Plan) -> dict[str, bytes]:
    """Deferred content by fragment id, byte-exact from the source."""
    # Implemented in sprint 14.
    raise NotImplementedError("sprint 14: fragments")


def stream_chunks(
    source: bytes, plan: Plan, fragment_base: str, loader_src: str
) -> Iterator[bytes]:
    """Chunks for a streamed response (docs/interfaces.md, "stream")."""
    # Implemented in sprint 14.
    raise NotImplementedError("sprint 14: streaming")
