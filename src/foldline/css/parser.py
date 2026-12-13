"""CSS Syntax Level 3 tokenizer and parser.

Provides the parse entry points exercised by third_party/css-parsing-tests,
and converts results to that suite's JSON representation.

Implemented in sprint 5.
"""

from __future__ import annotations

from typing import Any


def parse_stylesheet(text: str) -> list[Any]:
    """Parse a stylesheet into qualified rules and at-rules."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: CSS parser")


def parse_rule_list(text: str) -> list[Any]:
    """Parse a list of rules."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: CSS parser")


def parse_one_rule(text: str) -> Any:
    """Parse exactly one rule."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: CSS parser")


def parse_declaration_list(text: str) -> list[Any]:
    """Parse a list of declarations (and at-rules)."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: CSS parser")


def parse_blocks_contents(text: str) -> list[Any]:
    """Parse a block's contents (declarations, at-rules, nested rules)."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: CSS parser")


def parse_one_declaration(text: str) -> Any:
    """Parse exactly one declaration."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: CSS parser")


def parse_component_value_list(text: str) -> list[Any]:
    """Parse a list of component values."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: CSS parser")


def parse_one_component_value(text: str) -> Any:
    """Parse exactly one component value."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: CSS parser")


def parse_anb(text: str) -> tuple[int, int] | None:
    """Parse the An+B microsyntax; None when invalid."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: An+B")


def to_test_json(node: Any) -> Any:
    """Convert parser output to the css-parsing-tests JSON representation."""
    # Implemented in sprint 5.
    raise NotImplementedError("sprint 5: css-parsing-tests format")
