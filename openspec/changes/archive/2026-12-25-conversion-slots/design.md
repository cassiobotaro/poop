# Design

## Context

ADR 84 adapts a slot when the class is built: `_PROTOCOL_SLOTS` in
`poop/types/meta.py` wraps the program's method, unwraps its answer and refuses
a wrong one by role. The converters live in `poop/transformers/` and match on
the wrappers POOP knows, so a program's object falls to the last case and a
program's subclass is taken for the builtin it extends. The decision is ADR
331, `the conversion slots join the adapted protocol slots`, which amends ADR
84.

## Goals / Non-Goals

**Goals:**

- One reading of the slots, shared by the converters, `%`, `Math` and `Cmath`.
- No cost for `int(3)`, `float(x)` and the other conversions of a plain builtin.

**Non-Goals:**

- Changing how the wrappers of `poop/types/` convert among themselves.

## Decisions

### 1. The four slots join `_PROTOCOL_SLOTS`

`__int__`, `__float__`, `__complex__` and `__bytes__` are adapted with the roles
`int value`, `float value`, `complex value` and `bytes value`. `__int__` shares
the check of `__index__`, so a `bool` narrows to its int and CPython does not
warn. Alternative: unwrap in each converter. Rejected: CPython also asks the
slot itself, from `%` and from `math`, and would meet a POOP value there.

### 2. The converters ask `programs_own` first, then match as today

`programs_own(type(value), slot)` in `poop/types/_unequal.py` already answers
whether the first class to hold a slot is the program's. A shared helper takes
the value and the slots in Python's order and answers the native result, or
nothing when the program wrote none. A value whose exact type is a POOP wrapper
skips it. Alternative: `hasattr(value, "__int__")`. Rejected: every wrapper has
the slot for its own use, so an override could not be told from the builtin's.

A program's `__index__` counts only when no class nearer in the MRO holds the
earlier slot. `class N(int)` with only `__index__` converts by the `__int__` of
`int`, as in Python. `complex` parses a text before it asks for any slot, so a
subclass of `str` is still read as its text there.

### 3. `%` and the guards of `Math` and `Cmath` use the same helper

The field object `%` receives answers `__int__`, `__float__` and `__bytes__`
only when what it stands for does, so CPython's own refusal keeps naming the
class. `a_number` is shared by a dozen mirrors, most of them out of scope, so
`Math` and `Cmath` read the slots before they call it.

## Risks / Trade-offs

- [A subclass that overrides a slot changes its answer] → It is the point of
  the change. The proposal marks it breaking and `MIGRATION.md` shows it.
- [A converter called in a loop grows slower] → The exact-type test comes
  first; task 2.5 measures `int(3)` before and after.
- [Other mirrors still refuse an object with `__float__`] → Named in the
  proposal and in ADR 331, so it is a known gap and not a surprise.
