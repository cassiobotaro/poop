# Proposal

## Why

A POOP program that logs a value too long to read whole has no way to
cut its text down, and `import reprlib` is refused (ADR 9). The project owner
asked for `reprlib` under the rules set for `Math` (ADR 94) and `Pprint`
(ADR 153). `recursive_repr` is a decorator, which POOP bans.

## What Changes

- **`Reprlib` is injected into every program**, beside the other injected
  classes, and has no instances: `Reprlib()` answers `Reprlib has no instances —
  send its functions to the class, as in Reprlib.repr(xs)`.
- **What the module offers is reached through `Reprlib`**, under `reprlib`'s names
  and with its parameters, as ADR 233 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import reprlib` is told where reprlib is**: `import is forbidden — reprlib is
  already in scope as Reprlib, as in Reprlib.repr(xs)`. Every other import's sentence
  lists `Reprlib`.
- **New ADR 233.**
- **Docs**: `README.md` (a *Reprlib* section), `MIGRATION.md` (the import row,
  a `reprlib` section and a `Reprlib` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `reprlib-type`: the injected `Reprlib` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Reprlib`, and `import reprlib` names
  `Reprlib`.

## Impact

- Code: `poop/types/reprlib_.py`, `poop/transformers/reprlib_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_reprlib.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0233-reprlib-is-an-injected-class-mirroring-part-of-the-reprlib-module.md`.

## Out of scope

- **`recursive_repr`.** It is a decorator.
- **The `repr_TYPE` methods of a Python subclass of `Repr`.** A POOP class cannot extend a library type's dispatch.
