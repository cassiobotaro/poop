# Proposal

## Why

A program's class can say how it becomes an `int`, a `float`, a `complex` or a
`bytes`, and POOP never asks it. `int(A())` refuses with `cannot convert A to
int` for a class that defines `__int__`, where Python converts, and a subclass
of `int`, `str` or `list` that overrides its conversion has the override
ignored without a word. ADR 84 left the conversion slots "for a change of their
own", and ADR 286 has since made such a difference a bug.

## What Changes

- `int(obj)` reads `__int__`, then `__index__`.
- `float(obj)` and `float.from_number(obj)` read `__float__`, then `__index__`.
- `complex(obj)`, both its parts, and `complex.from_number(obj)` read
  `__float__`, then `__index__`; the first part and `from_number` read
  `__complex__` before them. A `Decimal` and a `Fraction` convert too, as in
  Python.
- `bytes(obj)` reads `__bytes__` before anything else.
- The `%` operator reads them through its own codes: `%d` a program's
  `__int__`, `%f` its `__float__`, and `%b` of a `bytes` template its
  `__bytes__`.
- `Math` and `Cmath` take an object with `__float__` or `__index__`, and
  `Cmath` one with `__complex__`.
- **BREAKING**: a subclass of a builtin that overrides one of these slots is
  converted by its override. `int(N(1))`, for a `class N(int)` whose `__int__`
  answers `9`, answers `9` and no longer `1`.
- A slot that answers the wrong kind is refused by its role, as in `A's int
  value must be an int, got a str`.

Out of scope:

- `bytearray(obj)`, `"%x" % obj` and `Statistics`: Python does not read these
  slots there, and POOP already refuses as it does.
- `__trunc__`, `__floor__`, `__ceil__` and `__round__`: they round a value and
  do not change its kind.
- A float argument of the other mirrors (`Random`, `Colorsys`, `Wave`,
  `Threading` and the like): each has a guard with its own words, and none is a
  conversion the program asked for.
- Sending a slot as a message, `obj.__int__()`: `no_dunder_attribute` keeps
  refusing it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `protocol-slots`: a class's `__int__`, `__float__`, `__complex__` and
  `__bytes__` answer POOP values and are read by the converters, by `%` and by
  `Math` and `Cmath`.
- `float-type`: `from_number` converts an object that has a float value.
- `complex-type`: `from_number` converts an object that has a complex or a
  float value.

## Impact

- `poop/types/meta.py`: four more adapted slots.
- `poop/transformers/int.py`, `float.py`, `complex.py`, `_collection.py`: the
  converters.
- `poop/types/_argument.py`, `float.py`, `complex.py`, `math_.py`, `cmath_.py`,
  `_template_field.py`: the guards and `%`.
- ADR 331, which amends ADR 84, and the slot table of `MIGRATION.md`.
- No dependency changes.
