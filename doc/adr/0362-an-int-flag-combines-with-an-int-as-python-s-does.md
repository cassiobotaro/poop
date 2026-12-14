# 362. An IntFlag combines with an int as Python's does

Date: 2026-12-14

## Status

Accepted

Amends [103. Enum is injected as the six names a program imports from it](0103-enum-is-injected-as-the-six-names-a-program-imports-from-it.md)

## Context

POOP's `IntFlag` mixes in `Int` and `Flag`. `Int` keeps its number in a slot, so the members `enum` builds hold the native and `enum` takes the members' type to be `object`. Three things followed:

- `Bits(-1)`, every bit of a two-member flag, printed `-1`: the combination `enum` built for a negative number was given the number it was called with, not its `_value_`, `3`.
- `Bits.A & 3`, `3 | Bits.A` and `Bits.A ^ 3` answered a plain `int`: `Flag`'s operators take an `int` only when the members' type is `int`, so `Int`'s answered instead.
- `Bits.A.bit_invert()` answered `-2`, `Int`'s `-n - 1`, since `Int` comes before `Flag` in the class's MRO.

Python answers `3`, `Bits.A`, `Bits.A|4` and `Bits.B`. The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements.

## Decision

- A combination `enum` builds for an `IntFlag` holds its `_value_` as its number.
- `IntFlag` answers `&`, `|` and `^`, and their reflections, with a member or an `int` as Python's `IntFlag` does, answering a member. `EnumType` gives every `IntFlag` subclass these operators unless its class body writes its own, as `enum` gives `Flag`'s.
- `IntFlag.bit_invert` is `Flag`'s `~`: the members a value leaves out.

## Consequences

- `Bits(-1).print()`, `(Bits.A & 3).repr()` and `Bits.A.bit_invert()` answer as Python's do.
- An operand that is neither a member nor an `int` is refused as `Int`'s operators refuse it.
