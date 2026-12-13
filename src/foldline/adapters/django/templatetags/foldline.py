"""``{% load foldline %}`` tags, e.g. ``{% foldline_loader %}``.

Implemented in sprint 16.
"""

from django import template

register = template.Library()


@register.simple_tag
def foldline_loader() -> str:
    """Render the loader script tag."""
    # Implemented in sprint 16.
    raise NotImplementedError("sprint 16: Django template tag")
