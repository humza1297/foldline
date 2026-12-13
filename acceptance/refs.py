"""Independent references: the test-page manifest, Chromium fixtures, golden
expectations, and validators for the engine's layout and plan output.

Every format here is defined in docs/interfaces.md. PROTECTED FILE.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from acceptance.core import BUCKETS

FIXTURE_FORMAT = 1

# Properties the capture script records per rendered element (docs/interfaces.md).
CASCADE_PROPS: tuple[str, ...] = (
    "display", "position", "float", "clear", "box-sizing", "visibility",
    "font-family", "font-size", "font-weight", "font-style", "line-height",
    "white-space", "text-align", "text-transform", "letter-spacing", "word-spacing",
    "overflow-x", "overflow-y",
    "flex-direction", "flex-wrap", "justify-content", "align-items", "align-self",
    "flex-grow", "flex-shrink", "flex-basis",
    "border-top-width", "border-right-width", "border-bottom-width", "border-left-width",
    "border-top-style", "border-right-style", "border-bottom-style", "border-left-style",
)
LAYOUT_PROPS: tuple[str, ...] = (
    "margin-top", "margin-right", "margin-bottom", "margin-left",
    "padding-top", "padding-right", "padding-bottom", "padding-left",
    "width", "height",
)
STYLE_PROPS = CASCADE_PROPS + LAYOUT_PROPS

CATEGORIES = {
    "block", "text", "image-grid", "flex", "mixed-fonts", "nested", "golden", "cascade",
    "media", "django-admin", "template-site", "own-site", "table", "forms",
    "unsupported-grid", "unsupported-float", "unsupported-js", "unsupported-other", "js-dom",
}
UNSUPPORTED_CATEGORIES = {
    "unsupported-grid", "unsupported-float", "unsupported-js", "unsupported-other", "js-dom",
}
LICENSES = {
    "own", "MIT", "BSD-2-Clause", "BSD-3-Clause", "Apache-2.0", "CC0-1.0", "CC-BY-4.0",
    "Unlicense", "ISC", "0BSD",
}
REASONS = {
    "grid", "float", "position", "transform", "multicol", "table", "script", "js-sizing",
    "unknown-size", "unsupported-unit", "unsupported-css", "unsupported-font",
    "writing-mode", "iframe", "form-control", "page-refused",
}
DECISIONS = {"inline", "defer", "never-defer"}

SEGMENT_RE = re.compile(r"^([^/\[\]\s]+)\[(\d+)\]$")


class RefError(Exception):
    """A reference file is missing or invalid (the check FAILs)."""


def finite(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def parent_id(element_id: str) -> str | None:
    return element_id.rsplit("/", 1)[0] if "/" in element_id else None


def is_descendant(element_id: str, ancestor_id: str) -> bool:
    return element_id.startswith(ancestor_id + "/")


# --------------------------------------------------------------------------- manifest


def load_manifest(testpages: Path) -> dict[str, Any]:
    path = testpages / "manifest.json"
    if not path.is_file():
        raise RefError(f"{path.as_posix()} is missing (Sprint 0 creates it)")
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise RefError(f"testpages/manifest.json is not valid JSON: {exc}") from exc
    if not isinstance(manifest, dict) or not isinstance(manifest.get("pages"), list):
        raise RefError("testpages/manifest.json must be an object with a 'pages' list")
    return manifest


def manifest_errors(manifest: dict[str, Any], testpages: Path) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    listed_files: set[str] = set()
    for i, page in enumerate(manifest.get("pages", [])):
        where = f"pages[{i}]"
        if not isinstance(page, dict):
            errors.append(f"{where}: not an object")
            continue
        pid = page.get("id")
        if not isinstance(pid, str) or not pid or pid in seen:
            errors.append(f"{where}: missing or duplicate id {pid!r}")
            continue
        seen.add(pid)
        file = page.get("file")
        if not isinstance(file, str) or not (testpages / file).is_file():
            errors.append(f"{pid}: file {file!r} does not exist")
        else:
            listed_files.add(Path(file).as_posix())
            try:
                (testpages / file).read_bytes().decode("utf-8")
            except UnicodeDecodeError:
                errors.append(f"{pid}: page is not UTF-8")
        if file and Path(file).with_suffix("").as_posix() != pid:
            errors.append(f"{pid}: id must equal the file path without .html")
        lic = page.get("license")
        if lic not in LICENSES:
            errors.append(f"{pid}: license {lic!r} is not in the allowed list")
        if page.get("source") not in {"own", "django-admin", "template-site"}:
            errors.append(f"{pid}: source must be own, django-admin or template-site")
        if lic != "own" and not str(page.get("origin", "")).strip():
            errors.append(f"{pid}: origin (URL or description of where it came from) required")
        cats = page.get("categories")
        if not isinstance(cats, list) or not cats or not set(cats) <= CATEGORIES:
            errors.append(f"{pid}: categories must be a non-empty subset of the vocabulary")
        if not isinstance(page.get("js_sized", []), list):
            errors.append(f"{pid}: js_sized must be a list of element ids")
    for html in sorted(testpages.rglob("*.html")):
        rel = html.relative_to(testpages).as_posix()
        if rel not in listed_files:
            errors.append(f"{rel}: page not listed in manifest.json")
    return errors


def page_categories(page: dict[str, Any]) -> set[str]:
    return set(page.get("categories", []))


def is_supported_page(page: dict[str, Any]) -> bool:
    return not (page_categories(page) & UNSUPPORTED_CATEGORIES)


# --------------------------------------------------------------------------- fixtures


def fixture_path(fixtures: Path, page_id: str, bucket: str) -> Path:
    return fixtures / page_id / f"{bucket}.json"


def fixture_errors(obj: Any, page_id: str | None = None, bucket: str | None = None):
    """Validate one fixture. Returns (element_id or None, message) pairs."""
    errs: list[tuple[str | None, str]] = []
    if not isinstance(obj, dict):
        return [(None, "fixture is not a JSON object")]
    if obj.get("format") != FIXTURE_FORMAT:
        errs.append((None, f"format must be {FIXTURE_FORMAT}"))
    if page_id is not None and obj.get("page") != page_id:
        errs.append((None, f"page must be {page_id!r}"))
    if not re.fullmatch(r"[0-9a-f]{64}", str(obj.get("page_sha256", ""))):
        errs.append((None, "page_sha256 must be 64 lowercase hex digits"))
    b = obj.get("bucket")
    if b not in BUCKETS or (bucket is not None and b != bucket):
        errs.append((None, f"bucket {b!r} is wrong"))
    vp = obj.get("viewport")
    if b in BUCKETS and (
        not isinstance(vp, dict) or (vp.get("width"), vp.get("height")) != BUCKETS[b]
    ):
        errs.append((None, "viewport does not match the bucket"))
    if obj.get("device_scale_factor") != 1:
        errs.append((None, "device_scale_factor must be 1"))
    for key in ("chromium_version", "playwright_version", "captured_at"):
        if not isinstance(obj.get(key), str) or not obj.get(key):
            errs.append((None, f"{key} must be a non-empty string"))
    fc = obj.get("font_config")
    if not isinstance(fc, dict) or fc.get("mode") != "fonts-dir-only" or not isinstance(
        fc.get("fonts"), list
    ):
        errs.append((None, "font_config must be {mode: fonts-dir-only, fonts: [...]}"))
    doc = obj.get("document")
    if not isinstance(doc, dict) or not all(
        finite(doc.get(k)) and doc.get(k) >= 0 for k in ("scroll_width", "scroll_height")
    ):
        errs.append((None, "document.scroll_width/scroll_height must be numbers >= 0"))
    elements = obj.get("elements")
    if not isinstance(elements, list) or not elements:
        errs.append((None, "elements must be a non-empty list"))
        return errs
    seen: dict[str, dict] = {}
    children: dict[str, list[int]] = {}
    for i, el in enumerate(elements):
        if not isinstance(el, dict) or not isinstance(el.get("id"), str):
            errs.append((None, f"elements[{i}] has no id"))
            continue
        eid = el["id"]
        if eid in seen:
            errs.append((eid, "duplicate element id"))
            continue
        segs = eid.split("/")
        if segs[0] != "html" or (i == 0 and eid != "html"):
            errs.append((eid, "ids must start at html and html must come first"))
        bad_seg = False
        for seg in segs[1:]:
            if not SEGMENT_RE.match(seg):
                errs.append((eid, f"malformed id segment {seg!r}"))
                bad_seg = True
                break
        if bad_seg:
            continue
        if len(segs) > 1:
            par = parent_id(eid)
            if par not in seen:
                errs.append((eid, "parent does not come before the element"))
            m = SEGMENT_RE.match(segs[-1])
            children.setdefault(par, []).append(int(m.group(2)))
            expected_tag = m.group(1)
        else:
            expected_tag = "html"
        if el.get("tag") != expected_tag:
            errs.append((eid, f"tag {el.get('tag')!r} does not match the id"))
        box = el.get("box")
        if box is not None:
            if not isinstance(box, dict) or not all(
                finite(box.get(k)) for k in ("x", "y", "width", "height")
            ):
                errs.append((eid, "box must have finite x, y, width, height"))
            elif box["width"] < 0 or box["height"] < 0:
                errs.append((eid, "box width and height must be >= 0"))
            style = el.get("style")
            if not isinstance(style, dict) or not all(
                isinstance(style.get(p), str) for p in STYLE_PROPS
            ):
                errs.append((eid, "rendered element must have a style with every property"))
        seen[eid] = el
    for par, idx in children.items():
        if sorted(idx) != list(range(len(idx))):
            errs.append((par, "child indices are not 0..n-1 (missing or extra children)"))
    for key in ("layout_shift_entries", "lcp_entries"):
        if not isinstance(obj.get(key), list):
            errs.append((None, f"{key} must be a list"))
    for e in obj.get("layout_shift_entries") or []:
        if not isinstance(e, dict) or not finite(e.get("value")) or e["value"] < 0:
            errs.append((None, "layout_shift_entries need value >= 0"))
            break
    return errs


def load_fixture(fixtures: Path, page_id: str, bucket: str) -> dict[str, Any]:
    path = fixture_path(fixtures, page_id, bucket)
    if not path.is_file():
        raise RefError(f"missing fixture {page_id}/{bucket}.json")
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise RefError(f"fixture {page_id}/{bucket}.json is not valid JSON: {exc}") from exc
    errs = fixture_errors(obj, page_id, bucket)
    if errs:
        eid, msg = errs[0]
        raise RefError(f"fixture {page_id}/{bucket}.json invalid at {eid or 'top'}: {msg}")
    return obj


def body_id(fixture: dict[str, Any]) -> str | None:
    for el in fixture["elements"]:
        if el["tag"] == "body" and el["id"].count("/") == 1:
            return el["id"]
    return None


def counted_elements(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    """Rendered elements in the body subtree, body included (docs/interfaces.md)."""
    bid = body_id(fixture)
    if bid is None:
        return []
    return [
        el
        for el in fixture["elements"]
        if el.get("box") is not None and (el["id"] == bid or is_descendant(el["id"], bid))
    ]


# --------------------------------------------------------------------------- golden


def load_golden(golden_refs: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    if not golden_refs.is_dir():
        return out
    for path in sorted(golden_refs.glob("*.json")):
        try:
            out[path.stem] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise RefError(f"{path.name} is not valid JSON: {exc}") from exc
    return out


def golden_errors(name: str, obj: Any) -> list[str]:
    errs: list[str] = []
    if not isinstance(obj, dict) or obj.get("format") != 1:
        return [f"{name}: format must be 1"]
    if obj.get("page") != f"golden/{name}":
        errs.append(f"{name}: page must be 'golden/{name}'")
    buckets = obj.get("buckets")
    if not isinstance(buckets, dict) or set(buckets) != set(BUCKETS):
        return errs + [f"{name}: buckets must contain all three buckets"]
    for b, entry in buckets.items():
        for el in entry.get("elements", []):
            box = el.get("box")
            if not isinstance(el.get("id"), str) or not isinstance(box, dict) or not all(
                finite(box.get(k)) for k in ("x", "y", "width", "height")
            ):
                errs.append(f"{name}/{b}: element without id or finite box")
            if not str(el.get("why", "")).strip():
                errs.append(f"{name}/{b}/{el.get('id')}: 'why' derivation missing")
            if "lines" in el and not (isinstance(el["lines"], int) and el["lines"] >= 0):
                errs.append(f"{name}/{b}/{el.get('id')}: lines must be an int >= 0")
    return errs


# --------------------------------------------------------------------------- engine output


def layout_errors(obj: Any, bucket: str) -> list[str]:
    if not isinstance(obj, dict) or obj.get("format") != 1 or obj.get("bucket") != bucket:
        return ["layout output must be an object with format 1 and the right bucket"]
    els = obj.get("elements")
    if not isinstance(els, list) or not els:
        return ["layout output has no elements"]
    errs = []
    if not finite(obj.get("document_height")) or obj["document_height"] < 0:
        errs.append("document_height must be a number >= 0")
    seen = set()
    for el in els:
        eid = el.get("id") if isinstance(el, dict) else None
        if not isinstance(eid, str) or eid in seen:
            errs.append(f"missing or duplicate id {eid!r}")
            continue
        seen.add(eid)
        box = el.get("box")
        if box is not None and (
            not isinstance(box, dict)
            or not all(finite(box.get(k)) for k in ("x", "y", "width", "height"))
            or box["width"] < 0
            or box["height"] < 0
        ):
            errs.append(f"{eid}: box must be null or finite with width/height >= 0")
        if not isinstance(el.get("predictable"), bool):
            errs.append(f"{eid}: predictable must be true or false")
        elif not el["predictable"] and el.get("reason") not in REASONS:
            errs.append(f"{eid}: reason {el.get('reason')!r} is not in the vocabulary")
        ss = el.get("src_start")
        if ss is not None and not (isinstance(ss, int) and ss >= 0):
            errs.append(f"{eid}: src_start must be null or an int >= 0")
    return errs


def plan_errors(obj: Any, bucket: str) -> list[str]:
    if not isinstance(obj, dict) or obj.get("format") != 1 or obj.get("bucket") != bucket:
        return ["plan must be an object with format 1 and the right bucket"]
    els = obj.get("elements")
    if not isinstance(els, list) or not els:
        return ["plan has no elements"]
    if not finite(obj.get("cut")):
        return ["plan cut must be a number"]
    errs: list[str] = []
    roots: list[str] = []
    frag_ids: set[str] = set()
    by_id: dict[str, dict] = {}
    for el in els:
        eid = el.get("id") if isinstance(el, dict) else None
        if not isinstance(eid, str) or eid in by_id:
            errs.append(f"missing or duplicate id {eid!r}")
            continue
        by_id[eid] = el
        if el.get("decision") not in DECISIONS:
            errs.append(f"{eid}: decision {el.get('decision')!r} is invalid")
        ph = el.get("placeholder")
        if ph is not None:
            if el.get("decision") != "defer":
                errs.append(f"{eid}: placeholder on an element that is not deferred")
            if not isinstance(ph, dict) or not isinstance(ph.get("fragment"), str) or not (
                finite(ph.get("height")) and ph["height"] >= 0
            ):
                errs.append(f"{eid}: placeholder needs fragment and height >= 0")
            elif ph["fragment"] in frag_ids:
                errs.append(f"{eid}: duplicate fragment id")
            else:
                frag_ids.add(ph["fragment"])
                roots.append(eid)
        ss = el.get("src_start")
        if ss is not None and not (isinstance(ss, int) and ss >= 0):
            errs.append(f"{eid}: src_start must be null or an int >= 0")
    for eid, el in by_id.items():
        under = [r for r in roots if is_descendant(eid, r)]
        if under and (el.get("decision") != "defer" or el.get("placeholder") is not None):
            errs.append(f"{eid}: inside placeholder {under[0]} but not plainly deferred")
        if el.get("decision") == "defer" and el.get("placeholder") is None and not under:
            errs.append(f"{eid}: deferred without a placeholder root")
    return errs
