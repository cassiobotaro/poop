# Proposal

## Why

A POOP program that reads a mailbox over IMAP has no client, and `import
imaplib` is refused (ADR 9). The project owner asked for more modules, with
the network reached as in Python (ADRs 172 and 173).

## What Changes

- **`Imaplib` is injected into every program**, beside the other injected
  classes, and has no instances: `Imaplib()` answers `Imaplib has no instances —
  send its functions to the class, as in Imaplib.IMAP4("mail.example.com")`.
- **What the module offers is reached through `Imaplib`**, under `imaplib`'s names
  and with its parameters, as ADR 253 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import imaplib` is told where imaplib is**: `import is forbidden — imaplib is
  already in scope as Imaplib, as in Imaplib.IMAP4("mail.example.com")`. Every other import's sentence
  lists `Imaplib`.
- **New ADR 253.**
- **Docs**: `README.md` (a *Imaplib* section), `MIGRATION.md` (the import row,
  a `imaplib` section and a `Imaplib` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `imaplib-type`: the injected `Imaplib` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Imaplib`, and `import imaplib` names
  `Imaplib`.

## Impact

- Code: `poop/types/imaplib_.py`, `poop/transformers/imaplib_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_imaplib.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0253-imaplib-is-an-injected-class-mirroring-the-imaplib-module.md`.

## Out of scope

- **`IMAP4_stream`.** It runs a command, which POOP does not.
- **`idle`.** Its manager is iterated during the wait; left for a later decision.
- **An `ssl` context.** `IMAP4_SSL` and `starttls` take none only, as `HTTPSConnection` does (ADR 173).
