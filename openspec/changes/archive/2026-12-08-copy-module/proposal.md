# Proposal

## Why

A POOP program that needs an independent copy of a nested list, or of an
object of its own, writes the copy by hand, and `import copy` is refused
(ADR 9). The project owner asked for `copy` under the rules set for `Math`
(ADR 94): the module is an injected class, and a message lives on a POOP type
only when Python has a method of that type behind it. Python's `object` has no
`copy` or `deepcopy`, so the functions live on `Copy` alone.

## What Changes

- **`Copy` is injected into every program**, beside the other injected
  classes, and has no instances: `Copy()` answers `Copy has no instances —
  send its functions to the class, as in Copy.deepcopy(xs)`.
- **What the module offers is reached through `Copy`**, under `copy`'s names
  and with its parameters, as ADR 210 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import copy` is told where copy is**: `import is forbidden — copy is
  already in scope as Copy, as in Copy.deepcopy(xs)`. Every other import's sentence
  lists `Copy`.
- **New ADR 210.**
- **Docs**: `README.md` (a *Copy* section), `MIGRATION.md` (the import row,
  a `copy` section and a `Copy` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `copy-type`: the injected `Copy` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Copy`, and `import copy` names
  `Copy`.

## Impact

- Code: `poop/types/copy_.py`, `poop/transformers/copy_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_copy.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0210-copy-is-an-injected-class-mirroring-the-copy-module.md`.

## Out of scope

- **`deepcopy`'s `memo`.** It is the state of the `__deepcopy__` protocol,
  which a POOP class cannot define.
- **`__copy__`, `__deepcopy__` and `__replace__` in a program's class.** Every
  dunder definition is refused (ADR 31).
