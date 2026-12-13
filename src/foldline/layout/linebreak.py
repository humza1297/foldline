"""Line breaking: UAX #14 break opportunities and greedy line filling.

The Unicode data the engine needs at runtime must be generated into the
package from third_party/unicode-15.0.0/LineBreak.txt (the core cannot
read third_party/ at runtime once installed).

Implemented in sprint 8.
"""

from __future__ import annotations

from collections.abc import Callable


def break_opportunities(text: str) -> list[int]:
    """Code-point offsets i where a break before text[i] is allowed; len(text) last."""
    # Implemented in sprint 8.
    raise NotImplementedError("sprint 8: UAX #14")


def mandatory_breaks(text: str) -> list[int]:
    """Offsets where a break is required (after BK, CR, LF, NL)."""
    # Implemented in sprint 8.
    raise NotImplementedError("sprint 8: UAX #14")


def fill_lines(
    text: str, width: float, measure: Callable[[str], float]
) -> list[tuple[int, int]]:
    """Greedy line filling; returns (start, end) code-point ranges per line."""
    # Implemented in sprint 8.
    raise NotImplementedError("sprint 8: line filling")
