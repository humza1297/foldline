"""Which sprints each sprint depends on (PROTECTED).

Sprints are not strictly sequential: after Sprint 0 three tracks can run in parallel and join at
sprint 9 (docs/sprints.md, "Order and parallel tracks"). This table is the single source of truth
for that order. The runner uses it to decide:

- which ``sprint-K`` tags must exist, and be merged into the commit being judged, before sprint N
  can be accepted (the direct prerequisites ``DEPENDS[N]``);
- which earlier sprints' checks are re-run as regressions (all prerequisites, transitively);
- which skipped tests count as "for this or an earlier sprint" (C8) and which scaffold tests must
  already pass (C9): those of sprint N and its prerequisites;
- when a frozen folder is frozen (C2): once the sprint that freezes it is a prerequisite.
"""

from __future__ import annotations

LAST_SPRINT = 19

# sprint -> sprints that must be accepted (and merged) before it can be accepted.
# Only direct prerequisites are listed; prerequisites() follows them transitively.
DEPENDS: dict[int, tuple[int, ...]] = {
    0: (),
    # Track A: harness
    1: (0,),
    2: (1,),
    # Track B: HTML and CSS
    3: (0,),
    4: (3,),
    5: (4,),  # selectors are tested against parsed pages
    6: (5,),
    # Track C: fonts and text
    7: (0,),  # needs the bundled font from Sprint 0
    8: (2, 7),  # widths from the font reader; line counts on the golden pages of sprint 2
    # The tracks join
    9: (2, 6, 7),  # golden pages, computed styles, font metrics
    10: (8, 9),
    11: (10,),
    12: (9,),  # can run alongside 10 and 11
    13: (11, 12),
    14: (13,),
    15: (13,),  # can run alongside 14
    16: (14, 15),  # the adapters use the first response and the cache
    17: (14, 15),  # can run alongside 16
    18: (16, 17),
    19: (18,),
}

TRACKS = {
    "A (harness)": (1, 2),
    "B (HTML and CSS)": (3, 4, 5, 6),
    "C (fonts and text)": (7, 8),
}


def prerequisites(sprint: int) -> set[int]:
    """Every sprint that must be accepted before ``sprint``, followed transitively."""
    seen: set[int] = set()
    todo = list(DEPENDS[sprint])
    while todo:
        k = todo.pop()
        if k not in seen:
            seen.add(k)
            todo.extend(DEPENDS[k])
    return seen


def scope(sprint: int) -> set[int]:
    """``sprint`` and all its prerequisites: the sprints whose work must be finished."""
    return prerequisites(sprint) | {sprint}


def can_run_alongside(sprint: int) -> list[int]:
    """Sprints that neither depend on ``sprint`` nor are depended on by it."""
    return [k for k in DEPENDS if k != sprint and k not in prerequisites(sprint)
            and sprint not in prerequisites(k)]


def _check_table() -> None:
    assert set(DEPENDS) == set(range(LAST_SPRINT + 1))
    for k, deps in DEPENDS.items():
        assert all(d < k for d in deps), f"sprint {k} depends on a later sprint"
    assert prerequisites(LAST_SPRINT) == set(range(LAST_SPRINT))


_check_table()
