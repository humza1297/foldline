"""The engine command line exists and follows the exit-code contract (docs/interfaces.md)."""

from foldline.cli import COMMANDS
from tests.conftest import cli


def test_help_lists_every_command():
    proc = cli("--help")
    assert proc.returncode == 0
    out = proc.stdout.decode("utf-8")
    for name in COMMANDS:
        assert name in out


def test_unknown_command_is_usage_error():
    assert cli("no-such-command").returncode == 2
