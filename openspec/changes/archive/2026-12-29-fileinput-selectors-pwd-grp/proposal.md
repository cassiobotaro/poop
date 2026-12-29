# Proposal

## Why

ADR 286 closed the list of mirrored modules and left `fileinput`, `selectors`
and `pwd` out until the project owner asked for them. The project owner asked
for them, and for `grp`, once the eleventh round of bugs was merged.

## What Changes

- **`Fileinput`, `Selectors`, `Pwd` and `Grp` are injected into every
  program**, each a class with no instances that mirrors its Python module.
- **`import` of each names its mirror.**
- **New ADRs 351, 352, 353 and 354.**
- **Docs**: `README.md`, `MIGRATION.md` and `doc/stdlib.md`.

## Capabilities

### New Capabilities
- `fileinput-type`: the injected `Fileinput` class and what it answers.
- `selectors-type`: the injected `Selectors` class and what it answers.
- `pwd-type`: the injected `Pwd` class and what it answers.
- `grp-type`: the injected `Grp` class and what it answers.

### Modified Capabilities
- `no-import-validator`: `import fileinput`, `selectors`, `pwd` and `grp` name
  their mirrors.

## Impact

- Code: `poop/types/fileinput_.py`, `selectors_.py`, `pwd_.py`, `grp_.py` and
  `_accounts.py`, `poop/transformers/_injected.py`,
  `poop/validators/no_import.py`.
- Tests: one file for each module, and a program of each run in both languages
  in `tests/test_python_parity.py`.

## Out of scope

- `getopt`, which ADR 286 names beside these: `Argparse` reads a program's
  words, and it was not asked for.
