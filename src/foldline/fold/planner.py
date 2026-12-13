"""The fold planner: decide per element inline, defer or never-defer.

Refuse to defer when unsure: an element is deferred only if it and all its
descendants are predictable and its whole predicted box is below the cut.

Implemented in sprint 13.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from foldline.layout.box import LayoutResult


@dataclass
class PlanEntry:
    """The decision for one element."""

    element_id: str
    decision: str  # "inline", "defer" or "never-defer"
    reason: str | None = None
    fragment: str | None = None  # set on placeholder roots
    placeholder_height: float | None = None


@dataclass
class Plan:
    """The fold plan for one page and bucket."""

    bucket: str
    cut: float
    entries: list[PlanEntry] = field(default_factory=list)


def plan_fold(layout: LayoutResult) -> Plan:
    """Compute the fold plan from a layout result."""
    # Implemented in sprint 13.
    raise NotImplementedError("sprint 13: fold planner")
