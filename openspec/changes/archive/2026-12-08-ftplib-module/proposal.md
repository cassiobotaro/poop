# Proposal

## Why

A POOP program that moves files over FTP has no client, and `import ftplib`
is refused (ADR 9). The project owner asked for more modules, with the
network reached as in Python (ADRs 172 and 173).

## What Changes

- **`Ftplib` is injected into every program**, beside the other injected
  classes, and has no instances: `Ftplib()` answers `Ftplib has no instances —
  send its functions to the class, as in Ftplib.FTP("ftp.example.com")`.
- **What the module offers is reached through `Ftplib`**, under `ftplib`'s names
  and with its parameters, as ADR 254 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import ftplib` is told where ftplib is**: `import is forbidden — ftplib is
  already in scope as Ftplib, as in Ftplib.FTP("ftp.example.com")`. Every other import's sentence
  lists `Ftplib`.
- **New ADR 254.**
- **Docs**: `README.md` (a *Ftplib* section), `MIGRATION.md` (the import row,
  a `ftplib` section and a `Ftplib` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `ftplib-type`: the injected `Ftplib` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Ftplib`, and `import ftplib` names
  `Ftplib`.

## Impact

- Code: `poop/types/ftplib_.py`, `poop/transformers/ftplib_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_ftplib.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0254-ftplib-is-an-injected-class-mirroring-the-ftplib-module.md`.

## Out of scope

- **`ntransfercmd`, `transfercmd`, `makeport`, `makepasv`, `sendport` and `sendeprt`.** They hand out or need a socket, which POOP has no type for.
- **An `ssl` context.** `FTP_TLS` takes none only, as `HTTPSConnection` does (ADR 173).
