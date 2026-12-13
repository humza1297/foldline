"""HTML tokenizer following the WHATWG tokenization algorithm.

Turns a document string into tokens (DOCTYPE, start tag, end tag, comment,
character) plus parse errors, and records each tag's source byte offsets so
the fold planner can splice the original bytes later. Output must agree with
the html5lib tokenizer tests in third_party/html5lib-tests/tokenizer.

Implemented in sprint 3.
"""

from __future__ import annotations

from dataclasses import dataclass, field

INITIAL_STATES: tuple[str, ...] = (
    "Data state",
    "PLAINTEXT state",
    "RCDATA state",
    "RAWTEXT state",
    "Script data state",
    "CDATA section state",
)


@dataclass
class Token:
    """One token. ``kind`` is DOCTYPE, StartTag, EndTag, Comment or Character."""

    kind: str
    name: str = ""
    data: str = ""
    attrs: list[tuple[str, str]] = field(default_factory=list)
    self_closing: bool = False
    public_id: str | None = None
    system_id: str | None = None
    force_quirks: bool = False
    src_start: int | None = None  # byte offset of the token in the UTF-8 source
    src_end: int | None = None


@dataclass
class ParseError:
    """A tokenizer parse error with its WHATWG error code and 1-based position."""

    code: str
    line: int
    col: int


def tokenize(
    text: str,
    initial_state: str = "Data state",
    last_start_tag: str | None = None,
) -> tuple[list[Token], list[ParseError]]:
    """Tokenize ``text`` starting in ``initial_state``."""
    # Implemented in sprint 3.
    raise NotImplementedError("sprint 3: HTML tokenizer")


def to_html5lib(tokens: list[Token]) -> list[list]:
    """Convert tokens to the html5lib tokenizer-test JSON representation."""
    # Implemented in sprint 3.
    raise NotImplementedError("sprint 3: html5lib token format")
