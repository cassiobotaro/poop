# Proposal

## Why

A POOP program cannot call or serve a remote procedure over XML-RPC:
`import xmlrpc` is refused (ADR 9). The project owner asked for more modules,
with the network reached as in Python (ADR 172).

## What Changes

- **`Xmlrpc` is injected into every program**, beside the other injected
  classes, and has no instances: `Xmlrpc()` answers `Xmlrpc has no instances —
  send its modules' classes messages, as in Xmlrpc.client.ServerProxy("http://localhost:8000")`.
- **What the module offers is reached through `Xmlrpc`**, under `xmlrpc`'s names
  and with its parameters, as ADR 256 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import xmlrpc` is told where xmlrpc is**: `import is forbidden — xmlrpc is
  already in scope as Xmlrpc, as in Xmlrpc.client.ServerProxy("http://localhost:8000")`. Every other import's sentence
  lists `Xmlrpc`.
- **New ADR 256.**
- **Docs**: `README.md` (a *Xmlrpc* section), `MIGRATION.md` (the import row,
  a `xmlrpc` section and a `Xmlrpc` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `xmlrpc-type`: the injected `Xmlrpc` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Xmlrpc`, and `import xmlrpc` names
  `Xmlrpc`.

## Impact

- Code: `poop/types/xmlrpc_.py`, `poop/transformers/xmlrpc_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_xmlrpc.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0256-xmlrpc-is-an-injected-class-holding-client-and-server.md`.

## Out of scope

- **`Transport` and `SafeTransport`.** The URI's scheme chooses.
- **The parser, marshaller and gzip machinery**, `escape`, `boolean`, `WRAPPERS` and `Server`.
- **The CGI handlers, `MultiPathXMLRPCServer`, `SimpleXMLRPCDispatcher`** and the documentation generator classes.
