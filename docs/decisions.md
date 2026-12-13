# Decisions (owned by the human)

Only the human writes in this file. Claude Code may propose a line, explain it in plain words
with an example, and wait; it never edits this file itself.

The acceptance runner reads only lines in these two formats (`docs/interfaces.md` section 9):

```
- ACCEPT-METRIC <check-id> <value>: <reason>
- RETAG acceptance-v<N> <commit>: <reason>
```

- `ACCEPT-METRIC` accepts a measured value below a target for one check (never for C1–C10,
  zero-defect checks such as "0 false deferrals", or checks without a direction).
- `RETAG` records a new baseline tag after a deliberate change to a protected file, or after
  freezing references (after sprint 0: fixtures, pages and font; after sprint 2: golden pages).

## Decisions

None yet.
