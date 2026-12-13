#!/usr/bin/env bash
# Acceptance runner for sprint N: scripts/accept.sh N [--only CHECK_ID]
# Runs the runner AS STORED IN the newest acceptance-vN tag merged into this branch (so an
# edited working copy of the runner never judges), against this checkout. The last line is
# "SPRINT N: AUTOMATED CHECKS ACCEPTED" or "SPRINT N: NOT ACCEPTED". PROTECTED FILE.
set -u
cd "$(dirname "$0")/.." || exit 1
ROOT=$(pwd)
if [ $# -lt 1 ] || [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  sed -n '2,5p' "$0"; exit 2
fi
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
TAG=$(git tag --merged HEAD -l 'acceptance-v*' 2>/dev/null | grep -E '^acceptance-v[0-9]+$' | sort -t v -k 2 -n | tail -n 1)
if [ -n "$TAG" ]; then
  TMP=$(mktemp -d)
  trap 'rm -rf "$TMP"' EXIT
  if git archive "$TAG" acceptance | tar -x -C "$TMP" 2>/dev/null; then
    echo "runner: acceptance/ from tag $TAG"
    "$PY" "$TMP/acceptance/accept.py" "$@" --root "$ROOT"
    exit $?
  fi
  echo "WARNING: could not extract acceptance/ from $TAG; using the working copy"
else
  echo "WARNING: no acceptance-vN tag yet; using the working copy of the runner (C2 will FAIL)"
fi
exec "$PY" acceptance/accept.py "$@" --root "$ROOT"
