#!/usr/bin/env bash
# Quick hygiene: ruff and pytest. The acceptance runner (scripts/accept.sh N) decides whether a
# sprint is done; this is only a fast check while working.
set -u
cd "$(dirname "$0")/.." || exit 1
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
status=0
echo "== ruff"; "$PY" -m ruff check . || status=1
echo "== pytest"; "$PY" -m pytest -q || status=1
exit $status
