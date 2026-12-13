#!/usr/bin/env bash
# Check the offline machine, create .venv, install the pinned packages from the machine's pip
# mirror (or from a local wheelhouse/ folder, if you add one) and run ruff and pytest.
# Usage: scripts/setup_offline.sh [--extras]
# Prints PASS / WARN / FAIL per step and a summary; exits 1 on any FAIL. See docs/offline.md.
set -u
cd "$(dirname "$0")/.." || exit 1

EXTRAS=0
for arg in "$@"; do
  case "$arg" in
    --extras) EXTRAS=1 ;;
    -h|--help) sed -n '2,5p' "$0"; exit 0 ;;
    *) echo "unknown option: $arg"; exit 2 ;;
  esac
done

PASSES=0; WARNS=0; FAILS=0
pass() { echo "PASS  $1"; PASSES=$((PASSES + 1)); }
warn() { echo "WARN  $1"; WARNS=$((WARNS + 1)); }
fail() { echo "FAIL  $1"; FAILS=$((FAILS + 1)); }

# 1. Linux x86_64
if [ "$(uname -s)" = "Linux" ] && [ "$(uname -m)" = "x86_64" ]; then
  pass "system: Linux x86_64"
else
  warn "system: not Linux x86_64 ($(uname -s) $(uname -m)); the packed wheels target Linux x86_64"
fi

# 2. Python 3.12
PY=""
for cand in python3.12 python3 python; do
  if command -v "$cand" >/dev/null 2>&1 && \
     "$cand" -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else 1)' 2>/dev/null; then
    PY="$cand"; break
  fi
done
if [ -n "$PY" ]; then
  pass "python: $("$PY" --version 2>&1) ($PY)"
else
  fail "python: Python 3.12 not found (the reference interpreter)"
fi

# 3. Optional local wheelhouse (not packed in the repository; see docs/offline.md)
USE_WHEELHOUSE=0
if [ -d wheelhouse ]; then
  if [ -f wheelhouse/SHA256SUMS ] && (cd wheelhouse && sha256sum --quiet -c SHA256SUMS) >/dev/null 2>&1; then
    pass "wheelhouse: local folder found, checksums OK"; USE_WHEELHOUSE=1
  else
    warn "wheelhouse: local folder found but SHA256SUMS missing or wrong; using the mirror instead"
  fi
fi

# 4. third_party
if [ -f third_party/SHA256SUMS ] && (cd third_party && sha256sum --quiet -c SHA256SUMS) >/dev/null 2>&1; then
  pass "third_party: $(grep -c . third_party/SHA256SUMS) files, checksums OK"
else
  fail "third_party: missing or checksum mismatch (cd third_party && sha256sum -c SHA256SUMS)"
fi

# 5. Fixtures
NFIX=$(find fixtures -name '*.json' 2>/dev/null | wc -l)
if [ "$NFIX" -gt 0 ]; then
  pass "fixtures: $NFIX files"
else
  warn "fixtures: none yet (expected until Sprint 0 is done)"
fi

# 6. Font with a license file
NFONT=$(find fonts -maxdepth 1 \( -iname '*.ttf' -o -iname '*.otf' \) 2>/dev/null | wc -l)
NLIC=$(find fonts -maxdepth 1 -type f \( -iname '*license*' -o -iname 'ofl*' -o -iname '*copying*' \) 2>/dev/null | wc -l)
if [ "$NFONT" -gt 0 ] && [ "$NLIC" -gt 0 ]; then
  pass "fonts: $NFONT font file(s) with a license file"
else
  warn "fonts: no font with a license file in fonts/ (expected until Sprint 0 is done)"
fi

# 7. Virtual environment
if [ -n "$PY" ]; then
  if [ -x .venv/bin/python ]; then
    pass "venv: .venv exists"
  elif "$PY" -m venv .venv >/dev/null 2>&1; then
    pass "venv: created .venv"
  else
    rm -rf .venv
    if "$PY" -m venv --without-pip --system-site-packages .venv >/dev/null 2>&1; then
      warn "venv without pip: created .venv with --without-pip --system-site-packages"
    else
      fail "venv: could not create .venv"
    fi
  fi
fi

VPY=.venv/bin/python
install() {  # $1 = requirements file
  if [ "$USE_WHEELHOUSE" -eq 1 ] && \
     "$VPY" -m pip install -q --no-index --find-links wheelhouse -r "$1" >/dev/null 2>&1; then
    pass "install: $1 from wheelhouse/ (--no-index)"
  elif "$VPY" -m pip install -q -r "$1" >/dev/null 2>&1; then
    pass "install: $1 from the pip mirror"
  else
    fail "install: $1 could not be installed (is a pinned version missing from the mirror? run: .venv/bin/python -m pip install -r $1)"
  fi
}
if [ -x "$VPY" ]; then
  install requirements/dev.txt
  if [ "$EXTRAS" -eq 1 ]; then install requirements/extras.txt; fi
  if "$VPY" -m pip install -q --no-index --no-build-isolation --no-deps -e . >/dev/null 2>&1; then
    pass "install: foldline (editable)"
  else
    warn "install: editable install of foldline failed; tests still use src/ via pytest's pythonpath"
  fi

  # 8. ruff and pytest
  if "$VPY" -m ruff check . >/dev/null 2>&1; then pass "ruff: no findings"
  else fail "ruff: findings (run: .venv/bin/python -m ruff check .)"; fi
  if OUT=$("$VPY" -m pytest -q 2>&1); then pass "pytest: $(echo "$OUT" | tail -n 1)"
  else fail "pytest: $(echo "$OUT" | tail -n 1) (run: .venv/bin/python -m pytest)"; fi
fi

echo
echo "SUMMARY: $PASSES PASS, $WARNS WARN, $FAILS FAIL"
if [ "$FAILS" -gt 0 ]; then exit 1; fi
echo "Next: source .venv/bin/activate"
exit 0
