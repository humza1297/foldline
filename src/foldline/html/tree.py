"""HTML tree builder following the WHATWG tree-construction algorithm.

Builds a Document from tokens (scripting disabled), including implied
elements, foster parenting, the adoption agency algorithm and templates.
Also defines the element identity used everywhere (docs/interfaces.md):
``html/body[1]/div[0]``, the element-only child-index path from <html>.

Implemented in sprint 4.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Node:
    """Base class of every tree node."""

    parent: Element | Document | None = field(default=None, repr=False)


@dataclass
class Text(Node):
    """A text node."""

    data: str = ""


@dataclass
class Comment(Node):
    """A comment node."""

    data: str = ""


@dataclass
class Element(Node):
    """An element. ``namespace`` is html, svg or math."""

    tag: str = ""
    namespace: str = "html"
    attrs: dict[str, str] = field(default_factory=dict)
    children: list[Node] = field(default_factory=list)
    src_start: int | None = None  # byte offset of the start tag; None if implied
    content_start: int | None = None  # byte offset just after the start tag
    content_end: int | None = None  # byte offset of the end tag, if any


@dataclass
class Document(Node):
    """The document root."""

    children: list[Node] = field(default_factory=list)
    doctype: str | None = None
    quirks_mode: str = "no-quirks"


def parse_document(source: str, *, scripting: bool = False) -> Document:
    """Parse a complete HTML document."""
    # Implemented in sprint 4.
    raise NotImplementedError("sprint 4: tree builder")


def element_id(element: Element) -> str:
    """Return the stable element identity, e.g. ``html/body[1]/div[0]``."""
    # Implemented in sprint 4.
    raise NotImplementedError("sprint 4: element identity")


def iter_elements(document: Document) -> list[Element]:
    """Return all elements in document order (template contents excluded)."""
    # Implemented in sprint 4.
    raise NotImplementedError("sprint 4: element iteration")


def dump_html5lib(document: Document) -> str:
    """Serialize the tree in the html5lib tree-construction test format."""
    # Implemented in sprint 4.
    raise NotImplementedError("sprint 4: html5lib tree format")
