# Proposal

## Why

A POOP program that runs tasks through `Async` has no way to keep a value per
task, such as the user a request belongs to, except passing it down every
call, and `import contextvars` is refused (ADR 9). The project owner asked for
`contextvars` under the rules set for `Math` (ADR 94), in the batch of modules
that need no decision of their own.

## What Changes

- **`Contextvars` is injected into every program**, beside the other injected
  classes, and has no instances: `Contextvars()` answers `Contextvars has no
  instances — send its functions to the class, as in
  Contextvars.ContextVar("user")`.
- **`ContextVar`, `Token` and `Context` are reached through `Contextvars`**,
  and `copy_context` is its message, as ADR 271 lists. `With` enters a
  `Token` and resets its variable; `Context.run` takes a block; a `Context`
  is read with `Dict`'s spelling.
- **A wrong kind is refused in POOP's words**, naming the message, and
  CPython's refusals that carry an address are worded without it.
- **`import contextvars` is told where contextvars is**: `import is forbidden —
  contextvars is already in scope as Contextvars, as in
  Contextvars.ContextVar("user")`. Every other import's sentence lists
  `Contextvars`.
- **New ADR 271.**
- **Docs**: `README.md` (a *Contextvars* section), `MIGRATION.md` (the import
  row, a `contextvars` section and a `Contextvars` reference), `AGENTS.md`
  (the injected names).

## Capabilities

### New Capabilities
- `contextvars-type`: the injected `Contextvars` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Contextvars`, and
  `import contextvars` names `Contextvars`.

## Impact

- Code: `poop/types/contextvars_.py`, `poop/transformers/contextvars_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_contextvars.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`,
  `doc/adr/0271-contextvars-is-an-injected-class-mirroring-the-contextvars-module.md`.

## Out of scope

- **`Async.create_task`'s `context` keyword.** `Async` is ADR 140's, and a
  task already copies the context it is started from.
