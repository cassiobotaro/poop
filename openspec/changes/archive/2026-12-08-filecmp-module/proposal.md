# Proposal

## Why

A POOP program that checks whether two files or two directory trees
differ has no spelling for it, and `import filecmp` is refused (ADR 9). The
project owner asked for `filecmp` under the rules set for `Math` (ADR 94) and
`Shutil` (ADR 217): the module is an injected class, a comparison is a POOP
type whose fields are attributes, and the disk is reached with no sandbox
(ADR 111).

## What Changes

- **`Filecmp` is injected into every program**, beside the other injected
  classes, and has no instances: `Filecmp()` answers `Filecmp has no instances —
  send its functions to the class, as in Filecmp.cmp("a.txt", "b.txt")`.
- **What the module offers is reached through `Filecmp`**, under `filecmp`'s names
  and with its parameters, as ADR 231 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import filecmp` is told where filecmp is**: `import is forbidden — filecmp is
  already in scope as Filecmp, as in Filecmp.cmp("a.txt", "b.txt")`. Every other import's sentence
  lists `Filecmp`.
- **New ADR 231.**
- **Docs**: `README.md` (a *Filecmp* section), `MIGRATION.md` (the import row,
  a `filecmp` section and a `Filecmp` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `filecmp-type`: the injected `Filecmp` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Filecmp`, and `import filecmp` names
  `Filecmp`.

## Impact

- Code: `poop/types/filecmp_.py`, `poop/transformers/filecmp_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_filecmp.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0231-filecmp-is-an-injected-class-mirroring-the-filecmp-module.md`.

## Out of scope

- **Nothing of `filecmp.__all__`.** Every name is mirrored.
