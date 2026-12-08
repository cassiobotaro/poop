# Proposal

## Why

A POOP program that takes the square root of a negative number, or works with
a complex number's phase and modulus, is refused by `Math` and has no other
spelling; `import cmath` is refused (ADR 9). The project owner asked for
`cmath` under the rules set for `Math` (ADR 94): the module is an injected
class, its constants are attributes, and a message lives on a POOP type only
when Python has a method of that type behind it. Python's `complex` has no
`sqrt` or `phase`, so the functions live on `Cmath` alone.

## What Changes

- **`Cmath` is injected into every program**, beside the other injected
  classes, and has no instances: `Cmath()` answers `Cmath has no instances —
  send its functions to the class, as in Cmath.sqrt(-1)`.
- **What the module offers is reached through `Cmath`**, under `cmath`'s names
  and with its parameters, as ADR 211 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import cmath` is told where cmath is**: `import is forbidden — cmath is
  already in scope as Cmath, as in Cmath.sqrt(-1)`. Every other import's sentence
  lists `Cmath`.
- **New ADR 211.**
- **Docs**: `README.md` (a *Cmath* section), `MIGRATION.md` (the import row,
  a `cmath` section and a `Cmath` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `cmath-type`: the injected `Cmath` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Cmath`, and `import cmath` names
  `Cmath`.

## Impact

- Code: `poop/types/cmath_.py`, `poop/transformers/cmath_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_cmath.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0211-cmath-is-an-injected-class-mirroring-the-cmath-module.md`.

## Out of scope

- **Messages on `complex`.** `(1j).sqrt()` has no Python method behind it.
