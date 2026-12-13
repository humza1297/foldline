"""The runner's own metric computations, exactly as docs/interfaces.md defines them.

The runner never trusts the harness or the engine for these numbers; it
recomputes them here from the frozen fixtures and the engine's raw output.
PROTECTED FILE.
"""

from __future__ import annotations

import math
import re
import statistics
from typing import Any

from acceptance.refs import counted_elements, is_descendant

IMPLIED_TAGS = {"html", "head", "body", "tbody", "tr", "colgroup"}
STYLE_OPEN = b"<style data-foldline-style>"
LOADER_OPEN = b"<script data-foldline-loader"
ATTR_RE = re.compile(rb' data-foldline="([^"]+)"')
HEIGHT_RULE_RE = re.compile(
    r'\[data-foldline="([^"]+)"\]\{height:([0-9]+(?:\.[0-9]+)?)px!important;'
)


def median(values: list[float]) -> float:
    return float(statistics.median(values)) if values else 0.0


def p95(values: list[float]) -> float:
    """Nearest-rank 95th percentile."""
    if not values:
        return 0.0
    s = sorted(values)
    k = max(0, math.ceil(0.95 * len(s)) - 1)
    return float(s[k])


def above_fold(box: dict[str, float] | None, viewport_height: float) -> bool:
    """Reference rule: rendered, height > 0 and top < viewport height."""
    return box is not None and box["height"] > 0 and box["y"] < viewport_height


def engine_binary(decision: str | None) -> str | None:
    if decision == "defer":
        return "defer"
    if decision in ("inline", "never-defer"):
        return "inline"
    return None


# --------------------------------------------------------------------------- fold


def fold_stats(fixture: dict[str, Any], plan: dict[str, Any]) -> dict[str, Any]:
    """Fold agreement and false deferrals for one page and bucket.

    Counted elements: rendered elements of the body subtree. An element missing
    from the plan disagrees; if it is above the fold it also counts as a false
    deferral (fail-safe: it is not guaranteed to be in the first response).
    """
    vh = fixture["viewport"]["height"]
    decisions = {e["id"]: e.get("decision") for e in plan.get("elements", [])}
    agree = 0
    false_deferrals: list[str] = []
    mismatches: list[str] = []
    counted = counted_elements(fixture)
    for el in counted:
        ref = "inline" if above_fold(el["box"], vh) else "defer"
        eng = engine_binary(decisions.get(el["id"]))
        if eng == ref:
            agree += 1
        else:
            mismatches.append(el["id"])
            if ref == "inline":
                false_deferrals.append(el["id"])
    return {
        "agree": agree,
        "total": len(counted),
        "false_deferrals": false_deferrals,
        "mismatches": mismatches,
    }


def placeholder_errors(fixture: dict[str, Any], plan: dict[str, Any]) -> list[tuple[str, float]]:
    """|placeholder height - reference border-box height| per placeholder root."""
    ref = {e["id"]: e.get("box") for e in fixture["elements"]}
    out = []
    for e in plan.get("elements", []):
        ph = e.get("placeholder")
        if not ph:
            continue
        box = ref.get(e["id"])
        ref_h = box["height"] if box else 0.0
        out.append((e["id"], abs(float(ph["height"]) - ref_h)))
    return out


# --------------------------------------------------------------------------- CLS


def _clip(rect, vx0, vy0, vx1, vy1):
    x, y, w, h = rect
    x0, y0, x1, y1 = max(x, vx0), max(y, vy0), min(x + w, vx1), min(y + h, vy1)
    if x1 <= x0 or y1 <= y0:
        return None
    return (x0, y0, x1, y1)


def union_area(rects: list[tuple[float, float, float, float]]) -> float:
    """Area of the union of rectangles given as (x0, y0, x1, y1)."""
    if not rects:
        return 0.0
    ys = sorted({r[1] for r in rects} | {r[3] for r in rects})
    area = 0.0
    for y0, y1 in zip(ys, ys[1:]):
        if y1 <= y0:
            continue
        spans = sorted((r[0], r[2]) for r in rects if r[1] <= y0 and r[3] >= y1)
        covered = 0.0
        cur0 = cur1 = None
        for a, b in spans:
            if cur1 is None or a > cur1:
                if cur1 is not None:
                    covered += cur1 - cur0
                cur0, cur1 = a, b
            else:
                cur1 = max(cur1, b)
        if cur1 is not None:
            covered += cur1 - cur0
        area += covered * (y1 - y0)
    return area


def calculated_cls(fixture: dict[str, Any], plan: dict[str, Any]) -> float:
    """Calculated CLS for one page and bucket (docs/interfaces.md, "Calculated CLS").

    Each placeholder swap is scored on its own with Chrome's formula
    (impact fraction x distance fraction), with the viewport scrolled so the
    placeholder's top is at the top of the viewport (clamped to the document),
    and the scores are summed. No 3 px movement threshold is applied.
    """
    vw = float(fixture["viewport"]["width"])
    vh = float(fixture["viewport"]["height"])
    doc_h = max(float(fixture["document"]["scroll_height"]), vh)
    boxes = {e["id"]: e.get("box") for e in fixture["elements"]}
    shiftable = [
        (el["id"], el["box"])
        for el in counted_elements(fixture)
        if el["box"]["width"] > 0 and el["box"]["height"] > 0
    ]
    total = 0.0
    for entry in plan.get("elements", []):
        ph = entry.get("placeholder")
        if not ph:
            continue
        pid = entry["id"]
        pbox = boxes.get(pid)
        if pbox is None:
            # Not rendered in the reference: its placeholder height vanishes on swap.
            # Fail-safe: count the full distance with impact 1.
            total += min(abs(float(ph["height"])) / max(vw, vh), 1.0)
            continue
        delta = pbox["height"] - float(ph["height"])
        if delta == 0:
            continue
        p_bottom = pbox["y"] + pbox["height"]
        top = max(0.0, min(pbox["y"], doc_h - vh))
        rects = []
        for eid, b in shiftable:
            if eid == pid or is_descendant(eid, pid) or b["y"] < p_bottom - 0.01:
                continue
            before = (b["x"], b["y"] - delta, b["width"], b["height"])
            after = (b["x"], b["y"], b["width"], b["height"])
            for r in (before, after):
                c = _clip(r, 0.0, top, vw, top + vh)
                if c:
                    rects.append(c)
        if not rects:
            continue
        impact = union_area(rects) / (vw * vh)
        distance = min(abs(delta) / max(vw, vh), 1.0)
        total += impact * distance
    return total


# --------------------------------------------------------------------------- responses


def is_long_page(fixture: dict[str, Any]) -> bool:
    return fixture["document"]["scroll_height"] >= 2 * fixture["viewport"]["height"]


def reassemble(first: bytes, fragments: dict[str, bytes]):
    """Rebuild the original page from a first response and its fragments.

    Returns (rebuilt bytes, removed ranges in original coordinates, errors).
    """
    errors: list[str] = []
    data = first
    for opener, closer, what in (
        (STYLE_OPEN, b"</style>", "style block"),
        (LOADER_OPEN, b"</script>", "loader script"),
    ):
        count = data.count(opener)
        if count > 1:
            errors.append(f"more than one {what}")
        if count == 0 and fragments:
            errors.append(f"{what} missing although there are fragments")
        if count == 1 and not fragments:
            errors.append(f"{what} present although nothing is deferred")
        i = data.find(opener)
        if i >= 0:
            j = data.find(closer, i)
            if j < 0:
                errors.append(f"{what} is not closed")
            else:
                data = data[:i] + data[j + len(closer):]
    out = bytearray()
    ranges: list[tuple[int, int]] = []
    seen: set[str] = set()
    pos = 0
    for m in ATTR_RE.finditer(data):
        fid = m.group(1).decode("utf-8", "replace")
        out += data[pos:m.start()]
        gt = data.find(b">", m.end())
        if gt < 0:
            errors.append(f"placeholder {fid}: start tag not closed")
            pos = m.end()
            break
        out += data[m.end():gt + 1]
        if fid in seen:
            errors.append(f"placeholder {fid} appears twice")
        seen.add(fid)
        frag = fragments.get(fid)
        if frag is None:
            errors.append(f"placeholder {fid} has no fragment")
            frag = b""
        start = len(out)
        out += frag
        ranges.append((start, start + len(frag)))
        pos = gt + 1
    out += data[pos:]
    unused = set(fragments) - seen
    if unused:
        errors.append(f"fragments without a placeholder: {sorted(unused)[:5]}")
    return bytes(out), ranges, errors


def start_tag_at(source: bytes, offset: int, tag: str) -> bool:
    """True if a start tag for ``tag`` begins at byte ``offset`` of the source."""
    want = b"<" + tag.lower().encode("utf-8", "replace")
    chunk = source[offset:offset + len(want) + 1].lower()
    return chunk[: len(want)] == want and (len(chunk) == len(want) or chunk[-1:] in b" \t\n\r\f/>")


def placeholder_heights_in_style(first: bytes) -> dict[str, float]:
    i = first.find(STYLE_OPEN)
    if i < 0:
        return {}
    j = first.find(b"</style>", i)
    text = first[i:j].decode("utf-8", "replace")
    return {m.group(1): float(m.group(2)) for m in HEIGHT_RULE_RE.finditer(text)}
