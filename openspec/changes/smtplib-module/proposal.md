# Proposal

## Why

A POOP program that sends mail builds the message with `Email` and has no
way to send it: `import smtplib` is refused (ADR 9). The project owner asked
for more modules, with the network reached as in Python (ADRs 172 and 173).

## What Changes

- **`Smtplib` is injected into every program**, beside the other injected
  classes, and has no instances: `Smtplib()` answers `Smtplib has no instances —
  send its functions to the class, as in Smtplib.SMTP("mail.example.com")`.
- **What the module offers is reached through `Smtplib`**, under `smtplib`'s names
  and with its parameters, as ADR 252 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import smtplib` is told where smtplib is**: `import is forbidden — smtplib is
  already in scope as Smtplib, as in Smtplib.SMTP("mail.example.com")`. Every other import's sentence
  lists `Smtplib`.
- **New ADR 252.**
- **Docs**: `README.md` (a *Smtplib* section), `MIGRATION.md` (the import row,
  a `smtplib` section and a `Smtplib` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `smtplib-type`: the injected `Smtplib` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Smtplib`, and `import smtplib` names
  `Smtplib`.

## Impact

- Code: `poop/types/smtplib_.py`, `poop/transformers/smtplib_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_smtplib.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0252-smtplib-is-an-injected-class-mirroring-the-smtplib-module.md`.

## Out of scope

- **An `ssl` context.** `SMTP_SSL` and `starttls` take none only, as `HTTPSConnection` does (ADR 173).
- **`LMTP`**, which `smtplib.__all__` does not list.
