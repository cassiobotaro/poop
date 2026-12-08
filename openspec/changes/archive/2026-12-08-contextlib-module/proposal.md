# Proposal

## Why

A POOP program that ignores one expected failure, runs a step in another
directory, captures what it prints or closes several files together has no
spelling for it, and `import contextlib` is refused (ADR 9). The project
owner asked for the part of `contextlib` that fits POOP's model: the managers
`With` can enter, and not `contextmanager`, `asynccontextmanager` or
`ContextDecorator`, which need `yield` or decorators.

## What Changes

- **`Contextlib` is injected into every program**, beside the other injected
  classes, and has no instances: `Contextlib()` answers `Contextlib has no instances —
  send its functions to the class, as in Contextlib.suppress(KeyError)`.
- **What the module offers is reached through `Contextlib`**, under `contextlib`'s names
  and with its parameters, as ADR 221 lists; `contextmanager`, `asynccontextmanager`,
  `ContextDecorator`, `aclosing`, `AsyncExitStack` and the two abstract bases are left out.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import contextlib` is told where contextlib is**: `import is forbidden — contextlib is
  already in scope as Contextlib, as in Contextlib.suppress(KeyError)`. Every other import's sentence
  lists `Contextlib`.
- **New ADR 221.**
- **Docs**: `README.md` (a *Contextlib* section), `MIGRATION.md` (the import row,
  a `contextlib` section and a `Contextlib` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `contextlib-type`: the injected `Contextlib` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Contextlib`, and `import contextlib` names
  `Contextlib`.

## Impact

- Code: `poop/types/contextlib_.py`, `poop/transformers/contextlib_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_contextlib.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0221-contextlib-is-an-injected-class-mirroring-part-of-the-contextlib-module.md`.

## Out of scope

- **`contextmanager`, `asynccontextmanager` and `ContextDecorator`.** They
  build a manager from a generator or apply one as a decorator; POOP has
  neither `yield` nor decorators a program writes.
- **`aclosing`.** It closes an async generator, which POOP cannot write.
- **`AsyncExitStack`, `AbstractContextManager` and
  `AbstractAsyncContextManager`.** The stack's async half waits on a later
  change; the bases are what a Python class inherits to become a manager.
