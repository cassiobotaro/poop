# Proposal

## Why

A POOP program cannot time a piece of code many times over: `import timeit`
is refused (ADR 9). The project owner asked for `timeit`, timing blocks only,
since code in a string would be `exec`.

## What Changes

- **`Timeit` is injected into every program**, beside the other injected
  classes, and has no instances.
- **`Timeit.Timer`, `Timeit.timeit`, `Timeit.repeat` and
  `Timeit.default_timer`** mirror `timeit`'s four names, with Python's
  parameters and defaults, as ADR 275 lists. The statement, the setup and the
  clock are blocks.
- **A string statement and a non-none `globals` are refused** in POOP's words.
- **`import timeit` is told where timeit is**. Every other import's sentence
  lists `Timeit`.
- **New ADR 275.**
- **Docs**: `README.md` (a *Timeit* section), `MIGRATION.md` (the import row,
  a `timeit` section and a `Timeit` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `timeit-type`: the injected `Timeit` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Timeit`, and `import timeit` names
  `Timeit`.

## Impact

- Code: `poop/types/timeit_.py`, `poop/transformers/timeit_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_timeit.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`,
  `doc/adr/0275-timeit-is-an-injected-class-mirroring-the-timeit-module.md`.

## Out of scope

- **Code in a string**, for `stmt`, `setup` or `globals`: it would be `exec`.
- **`Timer.print_exc` and `python -m timeit`.**
