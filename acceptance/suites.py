"""Loaders for the packed test suites (third_party/) and their comparison rules.

PROTECTED FILE.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from acceptance.refs import RefError

# --------------------------------------------------------------------------- html5lib tokenizer

_ESC_RE = re.compile(r"\\u([0-9A-Fa-f]{4})")


def _unescape(value: Any) -> Any:
    if isinstance(value, str):
        return _ESC_RE.sub(lambda m: chr(int(m.group(1), 16)), value)
    if isinstance(value, list):
        return [_unescape(v) for v in value]
    if isinstance(value, dict):
        return {_unescape(k): _unescape(v) for k, v in value.items()}
    return value


def normalize_tokens(tokens: Any) -> Any:
    """Merge adjacent Character tokens; drop a false self-closing flag."""
    if not isinstance(tokens, list):
        return tokens
    out: list[Any] = []
    for tok in tokens:
        if not isinstance(tok, list) or not tok:
            out.append(tok)
            continue
        if tok[0] == "Character" and out and isinstance(out[-1], list) and out[-1][:1] == [
            "Character"
        ]:
            out[-1] = ["Character", out[-1][1] + tok[1]]
            continue
        if tok[0] == "StartTag" and len(tok) == 4 and tok[3] is False:
            tok = tok[:3]
        out.append(list(tok))
    return out


def load_tokenizer_tests(directory: Path) -> list[dict[str, Any]]:
    files = sorted(directory.glob("*.test"))
    if not files:
        raise RefError(f"no tokenizer tests in {directory.as_posix()}")
    cases = []
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        for i, test in enumerate(data.get("tests", [])):  # xmlViolationTests are not used
            if test.get("doubleEscaped"):
                test = dict(test, input=_unescape(test["input"]), output=_unescape(test["output"]))
            for state in test.get("initialStates", ["Data state"]):
                cases.append(
                    {
                        "name": f"{path.name}#{i} [{state}] {test.get('description', '')}",
                        "input": test["input"],
                        "initial_state": state,
                        "last_start_tag": test.get("lastStartTag"),
                        "expected": normalize_tokens(test["output"]),
                    }
                )
    return cases


# --------------------------------------------------------------------------- html5lib tree


def parse_dat(text: str) -> list[dict[str, str]]:
    """Parse a tree-construction .dat file the way html5lib's TestData does."""
    tests: list[dict[str, str]] = []
    data: dict[str, str] = {}
    key = None
    for line in text.splitlines(keepends=True):
        if line.startswith("#"):
            heading = line[1:].strip()
            if data and heading == "data":
                data[key] = data[key][:-1]
                tests.append(data)
                data = {}
            key = heading
            data[key] = ""
        elif key is not None:
            data[key] += line
    if data:
        tests.append(data)
    for t in tests:
        for k, v in t.items():
            if v.endswith("\n"):
                t[k] = v[:-1]
    return tests


def strip_tree(text: str) -> str:
    lines = text.replace("\r\n", "\n").split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines)


def load_tree_tests(directory: Path) -> list[dict[str, Any]]:
    files = sorted(directory.glob("*.dat"))  # the 'scripted' subfolder is not used
    if not files:
        raise RefError(f"no tree-construction tests in {directory.as_posix()}")
    cases = []
    for path in files:
        for i, t in enumerate(parse_dat(path.read_text(encoding="utf-8"))):
            if "data" not in t or "document" not in t:
                continue
            cases.append(
                {
                    "name": f"{path.name}#{i}",
                    "data": t["data"],
                    "expected": strip_tree(t["document"]),
                    "fragment": "document-fragment" in t,
                    "script_on": "script-on" in t,
                }
            )
    return cases


def agreed_tree_subset(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Full documents with scripting off (docs/interfaces.md)."""
    return [c for c in cases if not c["fragment"] and not c["script_on"]]


# --------------------------------------------------------------------------- css

CSS_MODES = {
    "component_value_list": "component_value_list.json",
    "one_component_value": "one_component_value.json",
    "declaration_list": "declaration_list.json",
    "blocks_contents": "blocks_contents.json",
    "one_declaration": "one_declaration.json",
    "one_rule": "one_rule.json",
    "rule_list": "rule_list.json",
    "stylesheet": "stylesheet.json",
    "an_plus_b": "An+B.json",
}


def load_css_tests(directory: Path) -> dict[str, list[tuple[Any, Any]]]:
    out = {}
    for mode, name in CSS_MODES.items():
        path = directory / name
        if not path.is_file():
            raise RefError(f"missing {path.as_posix()}")
        items = json.loads(path.read_text(encoding="utf-8"))
        out[mode] = [(items[i], items[i + 1]) for i in range(0, len(items) - 1, 2)]
    return out


def css_equal(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(css_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(css_equal(a[k], b[k]) for k in a)
    return a == b


# --------------------------------------------------------------------------- unicode


def load_linebreak_tests(path: Path) -> list[tuple[str, list[int]]]:
    if not path.is_file():
        raise RefError(f"missing {path.as_posix()}")
    cases = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        chars: list[str] = []
        breaks: list[int] = []
        for tok in line.split()[1:]:
            if tok == "÷":
                breaks.append(len(chars))
            elif tok == "×":
                continue
            else:
                chars.append(chr(int(tok, 16)))
        cases.append(("".join(chars), breaks))
    return cases


def load_linebreak_classes(path: Path) -> list[tuple[int, int, str]]:
    if not path.is_file():
        raise RefError(f"missing {path.as_posix()}")
    ranges = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        cps, cls = (p.strip() for p in line.split(";"))
        lo, _, hi = cps.partition("..")
        ranges.append((int(lo, 16), int(hi or lo, 16), cls))
    return ranges


def mandatory_breaks(text: str, ranges: list[tuple[int, int, str]]) -> list[int]:
    """Positions after BK, CR (not before LF), LF and NL; the end is always one."""
    hard = {}
    for lo, hi, cls in ranges:
        if cls in ("BK", "CR", "LF", "NL"):
            for c in range(lo, hi + 1):
                hard[c] = cls
    out = []
    for i, ch in enumerate(text):
        cls = hard.get(ord(ch))
        if cls is None:
            continue
        if cls == "CR" and i + 1 < len(text) and text[i + 1] == "\n":
            continue
        out.append(i + 1)
    if not out or out[-1] != len(text):
        out.append(len(text))
    return sorted(set(out))
