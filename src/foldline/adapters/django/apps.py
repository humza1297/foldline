"""Django app config for the foldline adapter.

Implemented in sprint 16.
"""

from django.apps import AppConfig


class FoldlineConfig(AppConfig):
    """Registers the template tags; settings are read in the middleware."""

    name = "foldline.adapters.django"
    label = "foldline"
    verbose_name = "foldline"
