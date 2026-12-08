# Proposal

## Why

A POOP program that writes or reads a quoted-printable mail body has
`Binascii`'s `b2a_qp` and `a2b_qp`, but not the module mail code reaches for,
and `import quopri` is refused (ADR 9). The project owner asked for `quopri`
under the rules set for `Math` (ADR 94) and `Base64` (ADR 110).

## What Changes

- **`Quopri` is injected into every program**, beside the other injected
  classes, and has no instances: `Quopri()` answers `Quopri has no instances —
  send its functions to the class, as in Quopri.encodestring(b"a=b")`.
- **What the module offers is reached through `Quopri`**, under `quopri`'s names
  and with its parameters, as ADR 232 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import quopri` is told where quopri is**: `import is forbidden — quopri is
  already in scope as Quopri, as in Quopri.encodestring(b"a=b")`. Every other import's sentence
  lists `Quopri`.
- **New ADR 232.**
- **Docs**: `README.md` (a *Quopri* section), `MIGRATION.md` (the import row,
  a `quopri` section and a `Quopri` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `quopri-type`: the injected `Quopri` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Quopri`, and `import quopri` names
  `Quopri`.

## Impact

- Code: `poop/types/quopri_.py`, `poop/transformers/quopri_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_quopri.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0232-quopri-is-an-injected-class-mirroring-the-quopri-module.md`.

## Out of scope

- **Nothing of `quopri.__all__`.** Every name is mirrored.
