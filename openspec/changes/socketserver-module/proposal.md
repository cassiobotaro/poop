# Proposal

## Why

A POOP program serves HTTP through `Http.server` (ADR 200) and no other
protocol: `import socketserver` is refused (ADR 9). The project owner asked
for more modules, with the network reached as in Python (ADR 172).

## What Changes

- **`Socketserver` is injected into every program**, beside the other injected
  classes, and has no instances: `Socketserver()` answers `Socketserver has no instances —
  send its functions to the class, as in class Echo(Socketserver.StreamRequestHandler)`.
- **What the module offers is reached through `Socketserver`**, under `socketserver`'s names
  and with its parameters, as ADR 255 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import socketserver` is told where socketserver is**: `import is forbidden — socketserver is
  already in scope as Socketserver, as in class Echo(Socketserver.StreamRequestHandler)`. Every other import's sentence
  lists `Socketserver`.
- **New ADR 255.**
- **Docs**: `README.md` (a *Socketserver* section), `MIGRATION.md` (the import row,
  a `socketserver` section and a `Socketserver` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `socketserver-type`: the injected `Socketserver` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Socketserver`, and `import socketserver` names
  `Socketserver`.

## Impact

- Code: `poop/types/socketserver_.py`, `poop/transformers/socketserver_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_socketserver.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0255-socketserver-serves-through-a-program-s-handler-class.md`.

## Out of scope

- **`ForkingMixIn` and the forking servers.** They start processes.
- **`ThreadingMixIn`.** Its servers are mirrored already composed.
- **A server's hooks** (`verify_request`, `process_request`, `handle_error`, `handle_timeout`, `service_actions`).
