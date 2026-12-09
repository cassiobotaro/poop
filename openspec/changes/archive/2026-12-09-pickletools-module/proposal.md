# Proposal

## Why

A program handed a pickle cannot see what it holds without loading it, and
`import pickletools` is refused (ADR 9). The project owner asked for the
standard library modules that fit POOP and were still left out, `pickletools`
among them, under the rules set for `Math` (ADR 94).

## What Changes

- **`Pickletools` is injected into every program**, beside the other injected
  classes, and has no instances.
- **`dis`, `genops` and `optimize` are messages of `Pickletools`**: `dis`
  prints what Python prints, `genops` answers a `list` of `(name, arg, pos)`
  tuples, `optimize` a `bytes`.
- **A pickle `pickletools` cannot read is a `ValueError`** in its own words;
  a wrong kind is refused in POOP's words, naming the message.
- **`import pickletools` is told where pickletools is.** Every other import's
  sentence lists `Pickletools`.
- **New ADR 282.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `pickletools-type`: the injected `Pickletools` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Pickletools`, and `import
  pickletools` names `Pickletools`.

## Impact

- Code: `poop/types/pickletools_.py`, `poop/transformers/pickletools_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_pickletools.py`, `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, ADR 282.

## Out of scope

- **`dis`'s `memo`**, which carries Python's objects between calls.
- **A pickle read from a file**: a program reads the file's bytes first.
- **`OpcodeInfo`**: `genops` names each opcode with a `str`.
