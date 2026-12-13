"""Django middleware: turns full HTML responses into the engine's first response
and serves deferred fragments under /_foldline/<key>/<fragment-id>.

Implemented in sprint 16.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


class FoldlineMiddleware:
    """New-style Django middleware."""

    def __init__(self, get_response: Callable[[Any], Any]) -> None:
        self.get_response = get_response

    def __call__(self, request: Any) -> Any:
        # Implemented in sprint 16.
        raise NotImplementedError("sprint 16: Django middleware")
