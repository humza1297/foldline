# fonts/

This folder holds **the one font the engine and the capture both use**, plus its license file.
It is intentionally empty in the scaffold: no font was downloaded.

Sprint 0 checklist (the human):

1. Choose a font whose license permits bundling, for example the SIL Open Font License (OFL).
2. Put the font file (`.ttf` or `.otf`) here, with its license file next to it (for example
   `OFL.txt`).
3. Prefer a font whose kerning is in a legacy `kern` table. The engine's width model uses `cmap`,
   `hmtx` and `kern` only (no GPOS, no ligatures, `docs/interfaces.md`); with a GPOS-only font
   Chromium kerns text and the engine does not, so widths would differ slightly. To check a font,
   run `python acceptance/accept.py font-info fonts/<file>`: it lists the tables and the number
   of `kern` pairs.
4. The capture script restricts Chromium to this folder (fontconfig), so both sides measure text
   with the same font.

Until a font is here, `scripts/setup_offline.sh` prints a WARN and sprint checks that need it
fail with "no font in fonts/".
