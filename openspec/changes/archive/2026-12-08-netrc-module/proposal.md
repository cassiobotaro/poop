# Proposal

## Why

A POOP program that logs in to a server through `Ftplib`, `Poplib`,
`Smtplib` or `Imaplib` has nowhere standard to read the password from, and
`import netrc` is refused (ADR 9). The project owner asked for `netrc` under
the rules set for `Math` (ADR 94), in the batch after the network modules.

## What Changes

- **`Netrc` is injected into every program**, beside the other injected
  classes, and has no instances: `Netrc()` answers `Netrc has no instances —
  send its functions to the class, as in Netrc.netrc().authenticators("example.com")`.
- **`Netrc.netrc` reads a `.netrc` file**, `~/.netrc` when none is named, with
  `hosts`, `macros` and `authenticators` as ADR 265 lists.
- **`Netrc.NetrcParseError`** is the mirror a malformed file raises.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import netrc` is told where netrc is**: `import is forbidden — netrc is
  already in scope as Netrc, as in Netrc.netrc().authenticators("example.com")`.
  Every other import's sentence lists `Netrc`.
- **New ADR 265.**
- **Docs**: `README.md` (a *Netrc* section), `MIGRATION.md` (the import row,
  a `netrc` section and a `Netrc` reference), `AGENTS.md` (the injected names
  and the disk).

## Capabilities

### New Capabilities
- `netrc-type`: the injected `Netrc` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Netrc`, and `import netrc` names
  `Netrc`.

## Impact

- Code: `poop/types/netrc_.py`, `poop/transformers/netrc_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_netrc.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0265-netrc-is-an-injected-class-mirroring-the-netrc-module.md`.

## Out of scope

- **Nothing of `netrc.__all__`.** Every name is mirrored.
