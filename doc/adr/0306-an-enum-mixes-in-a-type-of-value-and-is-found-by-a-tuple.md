# 306. An enum mixes in a type of value and is found by a tuple

Date: 2026-12-24

## Status

Accepted

Amends [103. Enum is injected as the six names a program imports from it](0103-enum-is-injected-as-the-six-names-a-program-imports-from-it.md)

## Context

Four things Python's `enum` does failed under POOP:

- `class Color(str, Enum)` and `class Level(int, Enum)`, the spelling older than `StrEnum`, raised a metaclass conflict: a bare builtin name is a class whose metaclass answers a call with its converter, and an enum's metaclass answers it with a member.
- `Planet((3, 4))` raised `(3, 4) is not a valid Planet` for a member whose value is that tuple, and `Planet.includes((3, 4))` answered `False`: the member holds a native tuple. `Planet(3, 4)`, which Python reads as the same lookup, was refused.
- `X = auto(), "label"` kept the `auto()` in the value.
- `_generate_next_value_` and `_missing_` were handed Python's natives, which answer no message. ADR 103 calls the two unreachable, and a class body writes them without a refusal.

## Decision

- An enum's bases are the wrappers behind the builtin names, so any type of value mixes in. A member answers that type's messages and prints as an enum's member, `Color.RED`, as Python's does; `IntEnum`, `StrEnum` and `IntFlag` still print as their values.
- A lookup crosses a `tuple`, and takes the elements as separate arguments.
- `auto()` in a tuple is replaced as one on its own is.
- The two hooks are handed POOP values, and `none` from `_missing_` says that no member answers.

## Consequences

- An enum written before Python 3.11 runs unchanged.
- `Color(1, 2)` is a lookup that finds no member, a `ValueError`, where it was refused as a `TypeError`.
