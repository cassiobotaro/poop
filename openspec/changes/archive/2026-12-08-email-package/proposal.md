# Proposal

## Why

A POOP program cannot build or read an e-mail message: `import email` is
refused (ADR 9). The project owner asked for Python's `email` package (not
sending, which is `smtplib`), under the rules of ADR 94 and ADR 115. `email`
is a package whose work is spread over submodules a program reaches by their
dotted names.

## What Changes

- **`Email` is injected into every program** and has no instances.
- **The package's `message_from_*` functions are its messages**, and
  `message`, `parser`, `policy`, `utils` and `errors` are its attributes, as
  in Python: `Email.message.EmailMessage`, `Email.policy.default`,
  `Email.utils.formataddr`.
- **A message is a POOP type** answering Python's `Message`, `MIMEPart` and
  `EmailMessage` methods; its headers are its collection (`at`, `at_put`,
  `len`, `includes`); `policy`, `preamble`, `epilogue` and `defects` are
  attributes.
- **A policy is a POOP type** with read-only settings and `clone`.
- **Parsers read a `File`**; `email.errors`' exceptions are mirrored.
- **Header injection is refused** as Python refuses it.
- **`import email…` is told where it is.** Every other import's sentence
  lists `Email`.
- **New ADR 191.** Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `email-type`: the injected `Email` class, its submodules, messages,
  policies and parsers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Email`, and an import from
  `email` names it.

## Impact

- Code: `poop/types/email_.py`, `poop/transformers/email_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_email.py`, `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`,
  `test_iterator_protocol.py`, `test_python_attributes.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0191-*.md`.

## Out of scope

- Sending (`smtplib`), `email.mime`, `email.header`, `email.charset`,
  `email.generator`, `email.headerregistry`, the `FeedParser`s, and header
  objects' parsed attributes.
