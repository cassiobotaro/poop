# Proposal

## Why

A POOP program that reads a mailbox over POP3 has no client, and `import poplib`
is refused (ADR 9). The project owner asked for more modules, with the
network reached as in Python (ADRs 172 and 173).

## What Changes

- **`Poplib` is injected into every program**, beside the other injected
  classes, and has no instances: `Poplib()` answers `Poplib has no instances —
  send its functions to the class, as in Poplib.POP3("mail.example.com")`.
- **What the module offers is reached through `Poplib`**, under `poplib`'s names
  and with its parameters, as ADR 251 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import poplib` is told where poplib is**: `import is forbidden — poplib is
  already in scope as Poplib, as in Poplib.POP3("mail.example.com")`. Every other import's sentence
  lists `Poplib`.
- **New ADR 251.**
- **Docs**: `README.md` (a *Poplib* section), `MIGRATION.md` (the import row,
  a `poplib` section and a `Poplib` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `poplib-type`: the injected `Poplib` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Poplib`, and `import poplib` names
  `Poplib`.

## Impact

- Code: `poop/types/poplib_.py`, `poop/transformers/poplib_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_poplib.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0251-poplib-is-an-injected-class-mirroring-the-poplib-module.md`.

## Out of scope

- **An `ssl` context.** `POP3_SSL` and `stls` take none only, as `HTTPSConnection` does (ADR 173).
