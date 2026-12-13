"""Media query evaluation against a viewport bucket.

The environment is fixed (docs/interfaces.md): screen, light colour scheme,
hover and fine pointer, device pixel ratio 1, viewport = the bucket.

Implemented in sprint 6.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MediaEnvironment:
    """The media features a query is evaluated against."""

    width: int
    height: int
    resolution_dppx: float = 1.0
    color_scheme: str = "light"
    hover: str = "hover"
    pointer: str = "fine"


def evaluate(query_list: str, env: MediaEnvironment) -> bool:
    """Evaluate a media query list; unknown features evaluate to False."""
    # Implemented in sprint 6.
    raise NotImplementedError("sprint 6: media queries")
