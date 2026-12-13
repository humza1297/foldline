# Offline development

## The machine

The sprints run on a Linux desktop: x86_64, 4 CPU cores, 16 GB memory, over 200 GB free disk,
**no internet**, no GPU, no Docker, no sound. Python 3.12, git, tmux, Chrome and Playwright are
installed. pip may reach a package mirror that can lack new or unusual packages, so this
repository packs everything it needs. `apt-get`, Docker and native desktop toolkits are not
available; interfaces for humans are local HTML files opened in Chrome.

## What is packed, and why

| Folder | Size | What | Why |
|---|---|---|---|
| `third_party/` | 3.9 MB, 104 files + `SHA256SUMS` | html5lib-tests (tokenizer, tree construction), css-parsing-tests, Unicode 15.0.0 `LineBreak.txt` and `LineBreakTest.txt` | independent references for sprints 3, 4, 5 and 8 (`third_party/README.md`) |

**Python packages are not packed.** pytest, ruff and setuptools (`requirements/dev.txt`) and
Django, Flask and Pillow (`requirements/extras.txt`) are pinned to exact versions and installed
from the offline machine's pip mirror. An earlier version of this repository packed them as
wheels in `wheelhouse/`; they were removed because an upload security check rejects compiled
programs and other content inside third-party wheels. Playwright is not pinned; it is only
needed by `tools/capture_fixtures.py`, which runs online.

If the mirror lacks a pinned version, you can still bring the packages in by hand as a local
`wheelhouse/` folder (see "Making a local wheelhouse" below). `scripts/setup_offline.sh` uses it
when it is there; git ignores it, so it is never committed.

`.gitattributes` marks `third_party/**`, `fixtures/**`, `testpages/**`, `fonts/**` and
`references/**` as `-text` so their bytes (and checksums) never change with line-ending settings.

## First run

```
git clone <repository or bundle> foldline && cd foldline
git fetch --tags
scripts/setup_offline.sh            # add --extras from sprint 16 on
source .venv/bin/activate
```

`setup_offline.sh` checks the machine, verifies `third_party/`, creates `.venv`, installs the
pinned packages from the pip mirror (or from a local `wheelhouse/`), then runs ruff and pytest.
It prints `PASS`, `WARN` or `FAIL` per step and exits 1 on any `FAIL`.

## Known WARN and FAIL lines

| Line | Meaning | What to do |
|---|---|---|
| `WARN fonts: no font with a license file in fonts/` | Sprint 0 has not added the bundled font yet | expected until Sprint 0 is done |
| `WARN fixtures: none yet` | Sprint 0 has not captured the fixtures yet | expected until Sprint 0 is done |
| `WARN not Linux x86_64` | you are on another system | use the Linux desktop |
| `WARN venv without pip` | `python3 -m venv` could not install pip (`ensurepip` missing) | the script retries with `--without-pip` and `--system-site-packages`; report it if it still fails |
| `WARN wheelhouse: ... checksums` | a local `wheelhouse/` exists but its `SHA256SUMS` is missing or wrong | the mirror is used instead; fix or delete the folder |
| `FAIL install: ... could not be installed` | the mirror lacks a pinned version (Django 6.1.4 and Pillow 13.0.0 are recent) | tell your project contact which package and version; meanwhile make a local wheelhouse |

## Getting work off the machine

Use a git bundle (it keeps history and tags): `git bundle create foldline.bundle --all`, copy
the file, then on a connected machine `git clone foldline.bundle` and `git push --follow-tags`.
See `docs/workflow.md`.

## Changing pinned dependencies

`requirements/` is protected: a change goes in its own commit, then the human re-tags
(`docs/workflow.md`). Pin exact versions (`name==x.y.z`) and include every dependency, so the
mirror installs the same set everywhere.

## Making a local wheelhouse (only if the mirror lacks a pinned version)

On a connected machine, download Linux wheels into a short temporary folder (on Windows long
paths can fail) and copy it to the offline machine as `wheelhouse/` in the repository folder:

```
pip download --only-binary=:all: --platform manylinux2014_x86_64 \
  --platform manylinux_2_17_x86_64 --platform manylinux_2_28_x86_64 \
  --python-version 3.12 --implementation cp --abi cp312 --abi abi3 --abi none \
  -r requirements/dev.txt -r requirements/extras.txt -d /tmp/wh
cd /tmp/wh && sha256sum *.whl > SHA256SUMS
```

Then run `scripts/setup_offline.sh` again. The folder is git-ignored and never committed.
