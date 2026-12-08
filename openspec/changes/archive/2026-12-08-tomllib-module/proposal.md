# Proposal

## Why

A POOP program that reads its settings from a TOML file has no way to parse
them, and `import tomllib` is refused (ADR 9). `Path` (ADR 111) gave POOP
files, and `datetime`'s types (ADR 101) give TOML's dates a POOP value.

The project owner asked for Python's `tomllib` module under the rules set for
`Math` (ADR 94): the module is an injected class, and a message lives on a
POOP type only when Python has a builtin or a method of that type behind it.

## What Changes

- **`Tomllib` is injected into every program** and has no instances.
- **`Tomllib.loads` and `Tomllib.load`** parse a `str` and a binary `File`,
  with a `parse_float` block, and answer a POOP `dict`.
- **TOML dates and times answer as `Date`, `Time` and `DateTime`.**
- **`Tomllib.TOMLDecodeError` is the mirror of `tomllib.TOMLDecodeError`**,
  under `ValueError`.
- **`import tomllib` is told where tomllib is.** Every other import's sentence
  lists `Tomllib`.
- **New ADR 127.**
- **Docs**: `README.md` (a *Tomllib* section), `MIGRATION.md` (the import row,
  a `tomllib` section and a `Tomllib` reference), `AGENTS.md` (the injected
  names).

## Capabilities

### New Capabilities
- `tomllib-type`: the injected `Tomllib` class, its functions and its
  exception.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Tomllib`, and `import tomllib`
  names `Tomllib`.

## Impact

- Code: `poop/types/tomllib_.py`, `poop/transformers/tomllib_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_tomllib.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0127-*.md`.

## Out of scope

- **Writing TOML.** Python's standard library cannot either.
