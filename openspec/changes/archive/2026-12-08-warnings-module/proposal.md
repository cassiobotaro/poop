# Proposal

## Why

A POOP program that wants to tell its reader something is off, without
stopping, prints a line of its own, and `import warnings` is refused (ADR 9).
The modules POOP mirrors already warn, and `GetPassWarning` sits under
`Exception` because POOP had no `Warning` tree (ADR 272). The project owner
approved `warnings` with `warn`, the filters and `catch_warnings` entered with
`With`, mirroring the `Warning` tree.

## What Changes

- **`Warnings` is injected into every program**, beside the other injected
  classes, and has no instances: `Warnings()` answers `Warnings has no
  instances — send its functions to the class, as in Warnings.warn("careful")`.
- **`warn`, `filterwarnings`, `simplefilter`, `resetwarnings` and
  `catch_warnings`** are reached through `Warnings`, under `warnings`'s names
  and with its parameters, as ADR 274 lists.
- **The `Warning` tree is mirrored**: `Warning` under `Exception`, and its
  eleven builtin subclasses under it, as names a program writes. ADR 34 is
  amended.
- **`GetPassWarning` moves under `UserWarning`**, as in Python. ADR 272 is
  amended.
- **A warning names the program's line**, and the program is `__main__` to a
  filter's `module`.
- **`import warnings` is told where warnings is**, and every other import's
  sentence lists `Warnings`.
- **New ADR 274.**
- **Docs**: `README.md` (a *Warnings* section), `MIGRATION.md` (the import
  row, a `warnings` section, a `Warnings` reference and `GetPassWarning`'s
  parent), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `warnings-type`: the injected `Warnings` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Warnings`, and `import warnings`
  names `Warnings`.
- `exception-mirrors`: the `Warning` tree is mirrored.
- `getpass-type`: `GetPassWarning` sits under `UserWarning`.

## Impact

- Code: `poop/types/warnings_.py`, `poop/transformers/warnings_.py`,
  `poop/types/exceptions.py`, `poop/types/mirrors.py`,
  `poop/types/getpass_.py`, `poop/transformers/_registry.py`,
  `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_warnings.py`,
  `tests/test_types/test_getpass.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, ADRs 34, 272 and 274.

## Out of scope

- `showwarning`, `formatwarning`, `warn_explicit`, `deprecated`, `warn`'s
  `skip_file_prefixes` and `catch_warnings`'s `module`.
