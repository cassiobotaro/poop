# Proposal

## Why

A program that writes a summary or tidies up when it ends, however it ends,
has nowhere to put that code, and `import atexit` is refused (ADR 9). The
project owner asked for the standard library modules that fit POOP and were
still left out, `atexit` among them, under the rules set for `Math` (ADR 94).

## What Changes

- **`Atexit` is injected into every program**, beside the other injected
  classes, and has no instances.
- **`register` and `unregister` are messages of `Atexit`.** The blocks run
  when the interpreter exits, last registered first, after the report of an
  error that ended the program.
- **A failing block is reported in POOP's words** on standard error, and the
  others still run.
- **`import atexit` is told where atexit is.** Every other import's sentence
  lists `Atexit`.
- **New ADR 285.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `atexit-type`: the injected `Atexit` class and when its blocks run.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Atexit`, and `import atexit`
  names `Atexit`.

## Impact

- Code: `poop/types/atexit_.py`, `poop/transformers/atexit_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_atexit.py`, `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, ADR 285.
