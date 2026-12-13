"""Scaffold smoke tests (sprint 0): the package imports and its constants are right."""

import foldline
from foldline.fold.buckets import BUCKETS


def test_core_imports():
    import foldline.cache.store  # noqa: F401
    import foldline.cli  # noqa: F401
    import foldline.css.cascade  # noqa: F401
    import foldline.fold.planner  # noqa: F401
    import foldline.fonts.metrics  # noqa: F401
    import foldline.html.tree  # noqa: F401
    import foldline.layout.block  # noqa: F401


def test_version():
    assert isinstance(foldline.__version__, str) and foldline.__version__


def test_buckets_constant():
    assert [b.name for b in BUCKETS] == ["360x800", "768x1024", "1440x900"]
