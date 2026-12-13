"""Every tools/ and harness/ command line answers --help."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = sorted([*ROOT.glob("tools/*.py"), *ROOT.glob("harness/*.py")])


def test_every_cli_answers_help():
    scripts = [s for s in SCRIPTS if s.name != "__init__.py"]
    assert scripts
    for script in scripts:
        proc = subprocess.run([sys.executable, str(script), "--help"], capture_output=True,
                              cwd=ROOT, timeout=60)
        assert proc.returncode == 0, f"{script.name}: {proc.stderr.decode('utf-8', 'replace')}"
