"""Allow ``python -m foldline`` as a shortcut for ``python -m foldline.cli``."""

from foldline.cli import main

raise SystemExit(main())
