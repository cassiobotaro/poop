# Proposal

## Why

A POOP program that shows a nested `dict` or a long `list` has
`x.repr().print()`, which writes it on one line however long it is, and
`import pprint` is refused (ADR 9).

The project owner asked for Python's `pprint` module under the rules set for
`Math` (ADR 94) and amended by ADR 115: the module is an injected class, what
is an attribute in Python is an attribute in POOP, and a message lives on a
POOP type only when Python has a method of that type behind it.
`PrettyPrinter` is a POOP type, and a value is printed as POOP's printer
shows it, not as the wrapper Python sees.

## What Changes

- **`Pprint` is injected into every program**, beside the other mirrored
  modules, and has no instances. `PrettyPrinter` is an attribute of it.
- **Every `pprint` function is a message of `Pprint`**: `pprint`, `pformat`,
  `pp`, `isreadable`, `isrecursive` and `saferepr`, with `pprint`'s
  parameters.
- **`PrettyPrinter` is a POOP type** answering `pprint`, `pformat`,
  `isreadable` and `isrecursive`. `format`, `object`'s substitute for the
  builtin on every value, is left out.
- **A value crosses as its natives**: containers as native containers with
  their sharing and cycles, scalars as native scalars, anything else as the
  POOP object shown by its POOP `repr`. A cycle is shown as `[...]` or
  `{...}`, as `x.repr()` shows it.
- **`stream` must be absent**: POOP prints to the console only.
- **`import pprint` is told where pprint is**. Every other import's sentence
  lists `Pprint`.
- **New ADR 153.**
- **Docs**: `README.md` (a *Pprint* section), `MIGRATION.md` (the import row,
  a `pprint` section and a `Pprint` reference), `AGENTS.md` (the injected
  names).

## Capabilities

### New Capabilities
- `pprint-type`: the injected `Pprint` class and `PrettyPrinter`.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Pprint`, and `import pprint`
  names `Pprint`.

## Impact

- Code: `poop/types/pprint_.py`, `poop/transformers/pprint_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_pprint.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0153-*.md`.

## Out of scope

- **A `stream`**: POOP has no channel out but the console.
- **`PrettyPrinter.format`**, the hook a Python subclass overrides.
