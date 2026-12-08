# Proposal

## Why

A POOP program that hands an operator to a message that takes a block writes
a lambda for it (`xs.reduce(0, lambda a, b: a + b)`), and a sort by a field
writes `key=lambda row: row.at(1)`. `import operator` is refused (ADR 9).

The project owner asked for Python's `operator` module under the rules set for
`Math` (ADR 94): the module is an injected class, its constants are
attributes, and a message lives on a POOP type only when Python has a builtin
or a method of that type behind it. Python's types have no method that takes
both operands, so the functions live on `Operator` alone.

## What Changes

- **`Operator` is injected into every program**, beside the other injected
  classes, and has no instances.
- **Every name in Python 3.15's `operator.__all__` is reachable on it**, with
  its parameters. `attrgetter`, `itemgetter` and `methodcaller` are attributes
  holding classes, as in Python; the rest are messages.
- **The binary and in-place operators POOP keeps run through `operator`**, so
  they answer what the operator answers.
- **A function whose operator POOP replaced sends the replacing message**:
  `neg` sends `negated`, `getitem` sends `at`, `contains` sends `includes`.
- **`is_none` and `not_` take an operand on `Operator`**, through a metaclass
  of its own, where every other class answers them about itself.
- **`import operator` is told where operator is.** Every other import's
  sentence lists `Operator`.
- **New ADR 128.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `operator-type`: the injected `Operator` class, its functions and its three
  getter classes.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Operator`, and `import operator`
  names `Operator`.

## Impact

- Code: `poop/types/operator_.py`, `poop/transformers/operator_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_operator.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0128-*.md`.

## Out of scope

- **The dunder aliases** (`operator.__add__`), as no dunder is reachable.
- **Messages on the types.** `1.add(2)` has no Python method behind it.
