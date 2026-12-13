#!/usr/bin/env bash
# Human tool (no code needed): see acceptance/tools.py and docs/workflow.md. PROTECTED FILE.
#   scripts/try_page.sh PAGE BUCKET [--demo-planted]  overlay of predicted vs reference boxes
#   scripts/try_plan.sh PAGE BUCKET                   inline / deferred / never-deferred parts
#   scripts/try_text.sh "TEXT" WIDTH [--size PX]      how a text wraps at WIDTH px
#   scripts/try_stream.sh PAGE BUCKET                 serve the first response for Chrome
set -u
cd "$(dirname "$0")/.." || exit 1
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
exec "$PY" acceptance/accept.py try-stream "$@"
