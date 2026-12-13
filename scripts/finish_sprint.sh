#!/usr/bin/env bash
# Merge an accepted sprint into main: scripts/finish_sprint.sh N
# Run it in the main foldline folder (on branch main) after you accepted sprint N and typed
# git tag sprint-N in the sprint's folder. Merges exactly the accepted commit (the tag), then
# runs the quick checks. If the merge has conflicts, nothing is changed and it tells you what
# to ask Claude Code. PROTECTED FILE.
set -u
cd "$(dirname "$0")/.." || exit 1
if [ $# -ne 1 ] || ! [[ "$1" =~ ^[0-9]+$ ]] || [ "$1" -gt 19 ]; then
  sed -n '2,6p' "$0"; exit 2
fi
N=$1
if [ "$(git rev-parse --abbrev-ref HEAD)" != "main" ]; then
  echo "STOP: run this in the main foldline folder, on branch main."; exit 1
fi
if [ -n "$(git status --porcelain)" ]; then
  echo "STOP: the main folder has uncommitted changes (git status)."; exit 1
fi
if ! git rev-parse -q --verify "refs/tags/sprint-$N" >/dev/null; then
  echo "STOP: no tag sprint-$N. Accept the sprint first (docs/workflow.md)."; exit 1
fi
if git merge-base --is-ancestor "refs/tags/sprint-$N" main; then
  echo "Sprint $N is already merged into main."; exit 0
fi
newest() {  # newest acceptance-vN tag merged into $1
  git tag --merged "$1" -l 'acceptance-v*' | grep -E '^acceptance-v[0-9]+$' | sort -t v -k 2 -n | tail -n 1
}
BASE_MAIN=$(newest main)
BASE_SPRINT=$(newest "refs/tags/sprint-$N")
if ! git merge -q --no-ff --no-edit -m "Merge accepted sprint $N" "refs/tags/sprint-$N"; then
  git merge --abort
  echo
  echo "CONFLICT: sprint $N changed the same lines as work already in main. Nothing was changed."
  echo "Start Claude Code in this folder and paste:"
  echo "  Merge tag sprint-$N into main (git merge --no-ff refs/tags/sprint-$N) and resolve the"
  echo "  conflicts, keeping the work of both sides. Do not change protected files"
  echo "  (acceptance/protected.txt). Then run scripts/check.sh and show me its output."
  exit 1
fi
echo "Merged sprint $N into main. Running the quick checks..."
if [ -n "$BASE_MAIN" ] && [ -n "$BASE_SPRINT" ] && \
   ! git merge-base --is-ancestor "refs/tags/$BASE_MAIN" "refs/tags/$BASE_SPRINT" && \
   ! git merge-base --is-ancestor "refs/tags/$BASE_SPRINT" "refs/tags/$BASE_MAIN"; then
  NEXT=$(( $(git tag -l 'acceptance-v*' | grep -E '^acceptance-v[0-9]+$' | sed 's/acceptance-v//' | sort -n | tail -n 1) + 1 ))
  echo
  echo "NOTE: main ($BASE_MAIN) and sprint $N ($BASE_SPRINT) each have their own baseline of"
  echo "protected files. Make one baseline that contains both, here in the main folder:"
  echo "  git tag -a acceptance-v$NEXT -m \"Baseline after merging sprint $N\""
  echo "  then add to docs/decisions.md:"
  echo "  - RETAG acceptance-v$NEXT $(git log -1 --format=%h): merged baselines $BASE_MAIN and $BASE_SPRINT"
  echo "  and commit that line (git commit -am \"Record acceptance-v$NEXT\")."
fi
if scripts/check.sh >/dev/null 2>&1; then
  echo "PASS: ruff and pytest still pass on main."
else
  echo "WARN: ruff or pytest fails on main after the merge (run scripts/check.sh to see it)."
  echo "Ask Claude Code, in this folder, to fix it without changing protected files."
fi
echo "You may now delete the sprint's folder: git worktree remove ../foldline-sprint-$N"
