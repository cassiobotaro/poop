# Proposal

## Why

A POOP program that reads or files mail kept on disk has `Email` to parse one
message and nothing to hold many, and `import mailbox` is refused (ADR 9). The
project owner asked for `mailbox` in the next batch of modules, under the rules
set for `Math` (ADR 94), reusing `Email`'s `Message` type (ADR 191).

## What Changes

- **`Mailbox` is injected into every program**, beside the other injected
  classes, and has no instances: `Mailbox()` answers `Mailbox has no instances —
  send its types to the class, as in Mailbox.mbox("inbox")`.
- **`mbox`, `Maildir`, `MH` and `MMDF` are reached through `Mailbox`**, under
  `mailbox`'s names and with its parameters, read and written with `Dict`'s
  spelling, as ADR 266 lists. Their messages subclass `Email`'s `Message`.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import mailbox` is told where mailbox is**: `import is forbidden — mailbox
  is already in scope as Mailbox, as in Mailbox.mbox("inbox")`. Every other
  import's sentence lists `Mailbox`.
- **New ADR 266.**
- **Docs**: `README.md` (a *Mailbox* section), `MIGRATION.md` (the import row,
  a `mailbox` section and a `Mailbox` reference), `AGENTS.md` (the injected
  names and the disk sentence).

## Capabilities

### New Capabilities
- `mailbox-type`: the injected `Mailbox` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Mailbox`, and `import mailbox`
  names `Mailbox`.

## Impact

- Code: `poop/types/mailbox_.py`, `poop/transformers/mailbox_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_mailbox.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`, `tests/test_iterator_protocol.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`,
  `doc/adr/0266-mailbox-is-an-injected-class-mirroring-the-mailbox-module.md`.

## Out of scope

- **`Babyl` and `BabylMessage`.** Python 3.15's `Babyl` cannot read back a message it has just added, and reads its labels back as `bytes`.
- **`get_file`, a block as `factory`, a file as a message, `Maildir.colon`.** `get_bytes` answers the same bytes, Python's factory is handed a binary file, and `colon` is a class setting.
