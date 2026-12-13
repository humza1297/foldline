"""Deterministic generated inputs for robustness checks.

Seeds come from Context.seed(): fixed for ordinary checks, derived from the
current commit for zero-defect checks so inputs cannot be tuned in advance.
PROTECTED FILE.
"""

from __future__ import annotations

import random

HTML_SNIPPETS = [
    "<div>", "</div>", "<p>", "</p>", "<table>", "<td>", "<tr>", "</table>", "<!--", "-->",
    "<![CDATA[", "]]>", "<script>", "</script>", "<style>", "</style>", "<template>",
    "</template>", "<svg>", "<math>", "<select>", "<option>", "<b><i>", "</b>", "&amp;",
    "&#x0;", "&notin", "<a href='x'>", "</a>", "<li>", "<ul>", "<!DOCTYPE html>", "<br/>",
    "<img src=x>", "<frameset>", "<noscript>", "\x00", "\r\n", "<plaintext>", "<textarea>",
    "<title>", "</body>", "</html>", "<html a=b>", "<body c=d>", "<form>", "<button>",
]
CSS_SNIPPETS = [
    "{", "}", ";", ":", "@media (max-width: 1px) {", "@import url(x);", "/*", "*/", "'", '"',
    "\\", "url(", ")", "!important", "@supports (display:grid) {", "a > b + c ~ d",
    ":is(", ":not(", "::before", "[x=", "]", "#id", ".cls", "calc(1px + 2%)", "1e3px",
    "@font-face {", "--var: x;", "var(--var)", "\x00", "\n", "@layer a;", "&:hover {",
]
TEXT_POOLS = [
    "abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "0123456789",
    " ", "  \t", ".,;:!?()[]{}\"'-/", " ​­—–…",
    "一二三文字。、", "あいうアイ",
    "אבגابت", "́̈‍️",
    "\U0001f600\U0001f44d\U0001f3fd", "\n", "\r\n", " \u0085\u000b\u000c",
    "กขฃ", "가각가",
]


def rng_for(seed: int) -> random.Random:
    return random.Random(seed)


def mutate_text(src: str, rng: random.Random, snippets: list[str], n: int = 6) -> str:
    s = src
    for _ in range(n):
        op = rng.randrange(6)
        i = rng.randrange(len(s) + 1)
        j = min(len(s), i + rng.randrange(1, 64))
        if op == 0:
            s = s[:i] + s[j:]
        elif op == 1:
            s = s[:i] + rng.choice(snippets) + s[i:]
        elif op == 2:
            s = s[:i] + s[i:j] * rng.randrange(2, 5) + s[j:]
        elif op == 3 and s:
            k = rng.randrange(len(s) + 1)
            s = s[:k] + s[i:j] + s[k:]
        elif op == 4:
            s = s[:i] + "".join(rng.choice(snippets) for _ in range(rng.randrange(1, 8))) + s[i:]
        else:
            s = s[: max(1, i)]
    return s


def mutate_html(src: str, rng: random.Random) -> str:
    return mutate_text(src, rng, HTML_SNIPPETS, rng.randrange(1, 10))


def mutate_css(src: str, rng: random.Random) -> str:
    return mutate_text(src, rng, CSS_SNIPPETS, rng.randrange(1, 10))


def random_text(rng: random.Random, length: int) -> str:
    out = []
    while len(out) < length:
        pool = rng.choice(TEXT_POOLS)
        out.extend(rng.choice(pool) for _ in range(rng.randrange(1, 9)))
    return "".join(out[:length])


def mutate_bytes(data: bytes, rng: random.Random) -> bytes:
    b = bytearray(data)
    op = rng.randrange(4)
    if op == 0 and b:
        return bytes(b[: rng.randrange(len(b))])
    for _ in range(rng.randrange(1, 32)):
        if not b:
            break
        i = rng.randrange(len(b))
        if op == 1:
            b[i] = rng.randrange(256)
        elif op == 2:
            b[i] = 0xFF
        else:
            b[i:i + 4] = bytes(rng.randrange(256) for _ in range(4))
    return bytes(b)
