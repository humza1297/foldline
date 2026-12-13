#!/usr/bin/env bash
# Start sprint N in its own folder: scripts/start_sprint.sh N
# Run it in the main foldline folder (on branch main). It checks that every sprint N needs is
# accepted, tagged and merged into main (acceptance/sprintdeps.py), then creates the folder
# ../foldline-sprint-N on a new branch work/sprint-N. Several sprints can run at once, each in
# its own folder, when the table in docs/sprints.md allows it. PROTECTED FILE.
set -u
cd "$(dirname "$0")/.." || exit 1
if [ $# -ne 1 ] || ! [[ "$1" =~ ^[0-9]+$ ]] || [ "$1" -gt 19 ]; then
  sed -n '2,6p' "$0"; exit 2
fi
N=$1
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
if [ "$(git rev-parse --abbrev-ref HEAD)" != "main" ]; then
  echo "STOP: run this in the main foldline folder, on branch main (now: $(git rev-parse --abbrev-ref HEAD))."
  exit 1
fi
if git rev-parse -q --verify "refs/tags/sprint-$N" >/dev/null; then
  echo "STOP: sprint $N is already accepted (tag sprint-$N exists)."; exit 1
fi
DEPS=$("$PY" -c "import sys; sys.path.insert(0, '.'); from acceptance.sprintdeps import DEPENDS; print(*DEPENDS[$N])") || exit 1
missing=0
for d in $DEPS; do
  if ! git rev-parse -q --verify "refs/tags/sprint-$d" >/dev/null; then
    echo "NOT YET: sprint $d is not accepted (no tag sprint-$d)."; missing=1
  elif ! git merge-base --is-ancestor "refs/tags/sprint-$d" main; then
    echo "NOT YET: sprint $d is accepted but not merged into main: run scripts/finish_sprint.sh $d"; missing=1
  else
    echo "OK: sprint $d accepted and merged"
  fi
done
if [ "$missing" -ne 0 ]; then
  echo "Sprint $N cannot start yet. docs/sprints.md lists what each sprint needs."; exit 1
fi
DIR="../foldline-sprint-$N"
if git rev-parse -q --verify "refs/heads/work/sprint-$N" >/dev/null; then
  echo "Sprint $N was already started: its folder is $(git worktree list | grep "\[work/sprint-$N\]" | cut -d' ' -f1)"
  exit 0
fi
git worktree add -q "$DIR" -b "work/sprint-$N" main || exit 1
echo
echo "Sprint $N is ready in $DIR (branch work/sprint-$N). Next:"
echo "  cd $DIR"
echo "  scripts/setup_offline.sh        (add --extras for sprints 16 and later)"
echo "  then start Claude Code there and paste the prompt from docs/sprints/sprint-$(printf %02d "$N").md"
