"""Flask extension: same behaviour as the Django middleware.

Implemented in sprint 17.
"""

from __future__ import annotations

from typing import Any


class Foldline:
    """Usage: ``Foldline(app)`` or ``ext = Foldline(); ext.init_app(app)``."""

    def __init__(self, app: Any | None = None) -> None:
        self.app = app
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Any) -> None:
        """Register the after-request hook and the fragment route."""
        # Implemented in sprint 17.
        raise NotImplementedError("sprint 17: Flask extension")
