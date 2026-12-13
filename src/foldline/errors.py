"""Exceptions shared across the engine."""


class Unsupported(Exception):
    """The engine deliberately refuses to answer (CLI exit code 3). Never a guess."""
