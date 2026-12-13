# Workflow for the human (protected)

You decide whether each sprint is done. You never need to read or write code. Claude Code writes
everything; the acceptance runner measures it; you check the runner's last line, do a few manual
checks in Chrome, and commit.

## One-time setup on the offline desktop

1. **Clone, do not download a zip.** A zip has no history and no tags, and the runner needs both.
   Bring the repository over as a clone or a git bundle (see "Moving work" below), then:
   ```
   git fetch --tags
   git tag -l
   ```
   You must see `acceptance-v1` (and later `acceptance-v2`, `sprint-0`, ...).
2. Run the setup check:
   ```
   scripts/setup_offline.sh
   ```
   It prints `PASS`, `WARN` or `FAIL` per step and a summary. Any `FAIL` stops you: read the
   line, it says what is wrong. `WARN` lines are explained in `docs/offline.md`. From sprint 16
   on, run `scripts/setup_offline.sh --extras` once (Django, Flask, Pillow).
3. Every new terminal: `source .venv/bin/activate` (the setup script prints this).

## Which sprints can run now

Sprints do not have to be done one by one. `docs/sprints.md` lists, for every sprint, the sprints
it **needs** (accepted, tagged and merged into `main` first) and the ones it **can run in
parallel with**. After Sprint 0, three tracks are independent:

- Track A (harness): 1 → 2
- Track B (HTML and CSS): 3 → 4 → 5 → 6
- Track C (fonts and text): 7 → 8

They join at sprint 9. Doing everything in number order, one sprint at a time, always works
too; parallel sprints only save calendar time and mean more to review at once.

Your main `foldline` folder stays on branch `main`: it is where accepted sprints are collected.
Each sprint gets its own folder next to it (`../foldline-sprint-N`) on its own branch
(`work/sprint-N`), so two Claude Code sessions never touch the same files.

## Starting a sprint

1. In the main `foldline` folder:
   ```
   scripts/start_sprint.sh N
   ```
   It checks that the sprints N needs are accepted and merged (it prints `NOT YET: ...`
   otherwise) and creates the folder `../foldline-sprint-N`.
2. Go there and set it up (each folder has its own `.venv`):
   ```
   cd ../foldline-sprint-N
   scripts/setup_offline.sh
   ```
3. Open `docs/sprints/sprint-NN.md` and read the Goal, Why it matters and the Metrics table.
4. Start Claude Code **in that folder** and paste the **Prompt to start the sprint** from that
   page.
5. Claude Code first explains its plan **in plain words**. If anything is unclear, ask it to
   explain again more simply, with an example. Approve the plan or ask for changes.

To run a second sprint at the same time, repeat these steps for it in another terminal (a second
`tmux` window works well). Keep one Claude Code session per sprint folder.

## During the sprint

- Long jobs: run them inside `tmux` so they survive a closed window (`tmux new -s sprint`, detach
  with Ctrl-b then d, come back with `tmux attach -t sprint`).
- Look at progress yourself with the `try_*` tools; each writes an HTML file you open in Chrome:
  - `scripts/try_page.sh PAGE BUCKET`: predicted boxes (red dashed) over the reference (green)
    and the fold line (blue); prints `SAME` or the worst differences.
  - `scripts/try_plan.sh PAGE BUCKET`: which parts are inline, deferred or never deferred.
  - `scripts/try_text.sh "some text" WIDTH`: how a sentence wraps at a width in px.
  - `scripts/try_stream.sh PAGE BUCKET`: serves the first response locally; open the printed
    address in Chrome and scroll.
  PAGE is a page id from `testpages/manifest.json`, for example `handwritten/long-text`.
- `python acceptance/accept.py list` prints every check of every sprint.

## Red flags: stop and ask

- A protected file was changed (C2 fails, or `git status` shows a file listed in
  `acceptance/protected.txt`).
- Tests were deleted, renamed or skipped (C8, C9).
- A new dependency was added, or something was downloaded (the machine is offline; nothing new
  may be installed).
- Fixtures, golden pages, packed test suites or reference tables were regenerated or edited.
- Claude Code says "done" but does not show the runner's last line, or the line is not
  `SPRINT N: AUTOMATED CHECKS ACCEPTED`.
- Claude Code works on another sprint, or in another sprint's folder.

Ask: "Show me `git status` and `git diff --stat`, and explain each changed file in plain words."

## Ending a sprint

Steps 1–5 happen in the sprint's folder (`../foldline-sprint-N`), step 6 in the main folder.

1. In **your own terminal** (not through Claude Code):
   ```
   scripts/accept.sh N
   ```
   The last line must be `SPRINT N: AUTOMATED CHECKS ACCEPTED`.
2. Do the manual checks listed at the end of the output (and on the sprint page).
3. Commit:
   ```
   git add -A
   git commit -m "Sprint N: <milestone>"
   ```
4. Run `scripts/accept.sh N` again (C10 now confirms everything is committed). It must end with
   the ACCEPTED line.
5. Tag it:
   ```
   git tag sprint-N
   ```
6. Merge it into `main`, in the main `foldline` folder:
   ```
   cd ../foldline
   scripts/finish_sprint.sh N
   ```
   It merges exactly the accepted commit and runs the quick checks. The sprints that need N can
   start now. Three things it may print:
   - `CONFLICT`: two parallel sprints changed the same lines (most often the engine's command
     line file). Nothing was changed; it prints a prompt to give Claude Code in the main folder.
   - `NOTE: ... each have their own baseline`: both lines of work changed protected files (for
     example the fixtures were frozen on one track and the golden references on another). Type
     the tag and the `RETAG` line it prints.
   - `WARN: ruff or pytest fails`: the merged sprints do not work together yet; ask Claude Code,
     in the main folder, to fix it without changing protected files.
   When it says `PASS`, you may delete the sprint's folder:
   `git worktree remove ../foldline-sprint-N`.

## When Claude Code says a check is wrong

It must explain in plain words, with a concrete example, why the check is wrong, and what the
change would be. If you agree:

- The fix to a protected file goes in **its own commit**, separate from engine work.
- Then you create a new baseline tag and record it:
  ```
  git tag -a acceptance-v<N+1> -m "<what changed>"
  ```
  and add to `docs/decisions.md`:
  `- RETAG acceptance-v<N+1> <commit>: <reason in plain words>` (the commit is the first 7+
  characters from `git log -1 --format=%h`). Commit that line too.
- If instead a measured value is acceptable for now, add
  `- ACCEPT-METRIC <check-id> <value>: <reason>`. The runner refuses this for zero-defect checks
  (such as false deferrals) and the every-sprint checks C1–C10.

Never let Claude Code move or delete tags, or write in `docs/decisions.md`.

## Freezing references (after sprints 0 and 2)

Do this in the sprint's folder, before `scripts/finish_sprint.sh`. Tag numbers are shared by
all folders: always use the next number not yet in `git tag -l`. After sprint 0 is accepted and
committed: `git tag -a acceptance-v2 -m "Fixtures frozen"`, then
add `- RETAG acceptance-v2 <commit>: fixtures, test pages and font frozen` to
`docs/decisions.md`, commit, and `git tag sprint-0`. After sprint 2 do the same with
`acceptance-v3` ("golden references frozen").

## The decisions file

`docs/decisions.md` is yours. The runner reads only the two line formats above. Everything else
in the file is notes for people.

## Moving work off the offline machine

The machine has no internet, so work leaves it as a file:

```
git bundle create foldline-sprint-N.bundle --all
```

Copy the bundle file to a USB stick or the upload area. On another machine:
`git clone foldline-sprint-N.bundle foldline` (or `git fetch` from it into an existing clone),
then `git push --follow-tags` from there. Bundles keep all history and tags. To bring changes
in, do the reverse.

## Reporting tooling limits

If something does not work because of the machine (for example a package missing from the
mirror, a browser feature, a disk or memory limit), write down what you ran, what happened and
the exact message, and send it to your project contact. Claude Code keeps a short list in its
sprint report when it hits one.

## Glossary

- **Acceptance runner:** the program (`scripts/accept.sh N`) that decides whether a sprint's
  automated checks pass.
- **Bucket:** one of three screen sizes: 360x800 (phone), 768x1024 (tablet), 1440x900 (laptop).
- **CLS (cumulative layout shift):** how much visible content jumps while a page loads; lower
  is better; 0.01 is barely noticeable.
- **Commit:** a saved snapshot of the work in git.
- **Fixture:** a frozen file recording where a real browser put every element of a test page.
- **Fold:** the bottom edge of the screen before scrolling. "Above the fold" is visible at once.
- **Golden page:** a page simple enough that the right layout was worked out by hand.
- **Placeholder:** an empty box of the right height that holds space for content sent later.
- **Protected file:** a file Claude Code must not change (listed in `acceptance/protected.txt`).
- **Regression:** something that used to pass and now fails.
- **Tag:** a named bookmark on a commit (`sprint-3`, `acceptance-v1`).
- **Pinned versions:** the exact package versions in `requirements/`; the machine's pip mirror
  supplies them.
