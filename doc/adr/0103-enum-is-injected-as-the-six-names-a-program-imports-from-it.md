# 103. Enum is injected as the six names a program imports from it

Date: 2026-12-07

## Status

Accepted

Amended by [114. A Python attribute is an attribute](0114-a-python-attribute-is-an-attribute.md)

Amended by [279. An IntFlag combines with an int as Python's does](0279-an-int-flag-combines-with-an-int-as-python-s-does.md)

Amended by [288. An enum and a flag answer includes](0288-an-enum-and-a-flag-answer-includes.md)

Amended by [306. An enum mixes in a type of value and is found by a tuple](0306-an-enum-mixes-in-a-type-of-value-and-is-found-by-a-tuple.md)

Amended by [344. An enum and a flag answer the collection protocol](0344-an-enum-and-a-flag-answer-the-collection-protocol.md)

Amended by [357. Enum answers unique, verify, member and nonmember](0357-enum-answers-unique-verify-member-and-nonmember.md)

## Context

A POOP program could not name a fixed set of values. `import enum` is refused (ADR 9), and a class of constants (`RED = 1`) has no lookup by value, no iteration, no aliases and no `auto()`. The project owner asked for Python's `enum` module.

`Math`, `Random` and `Statistics` (ADRs 94 to 96) mirror a module as one injected class whose functions are messages. `enum` is used differently: a program declares an enum by subclassing one of its classes. Three shapes were weighed:

- the six names a Python program imports from `enum`, injected: `class Color(Enum): RED = auto()`;
- one injected `Enum` that carries the rest as attributes: `class Perms(Enum.Flag)`, `Enum.auto()`. Every enum would inherit `Flag`, `IntEnum` and `auto` as attributes, and a member named `Flag` would collide with one;
- a module object holding the classes, `class Color(Enums.Enum)`, which no Python program writes.

The project owner chose the six names.

How an enum is built mattered as much. POOP classes are built by `PoopMeta` (ADR 37), and `enum` builds its classes with `enum.EnumType`, whose class-body namespace records members as they are assigned. A metaclass deriving from both works once `PoopMeta.__new__` writes back only the class-body entries it wraps, since `enum`'s namespace refuses a second assignment to a member name. No validator needs relaxing: a class body may already assign names, and `auto()` is a call.

## Decision

`Enum`, `IntEnum`, `StrEnum`, `Flag`, `IntFlag` and `auto` are injected into every program, under Python's spelling.

Each base is a real `enum` class built by `EnumType`, a metaclass deriving from `PoopMeta` and `enum.EnumType`. Value lookup, aliases, `auto()` and the `Flag` algebra are CPython's. A member is an `Object`. `IntEnum` and `IntFlag` mix in `int`, and `StrEnum` mixes in `str`, so their members answer those types' messages and print as their values, as Python's do. A plain `Enum` or `Flag` member prints as the program writes it, `Color.RED`, for `str` and `repr` alike (ADR 10).

A member answers `name()` and `value()`. They are messages, because a POOP accessor is a message (ADR 94), where `enum` declares them as properties. A `Flag` member answers `contains`, `len`, `list`, `do` and `bit_invert` for `in`, `len`, iteration and `~`, which POOP bans.

The class answers `len`, `list`, `iter`, `do`, `at`, `contains` and `members` for `len(Color)`, `list(Color)`, `for c in Color`, `Color["RED"]`, `x in Color` and `Color.__members__`. `Color(1)` looks a member up by value, and a value no member holds raises the `ValueError` mirror with CPython's sentence. `Enum("Color", "RED GREEN")` builds an enum, as Python's functional API does.

Two kinds of member value reach `enum` as natives. A `tuple` value becomes a native `tuple` of POOP elements, which `enum` unpacks into the class's `__init__`. A `Flag` value becomes an `int`, which `enum`'s bit arithmetic needs; `value()` answers it as an `int` again.

`import enum` is answered with `import is forbidden — enum is already in scope as Enum, IntEnum, StrEnum, Flag, IntFlag and auto, as in class Color(Enum)`.

## Consequences

- A program can no longer bind any of the six names (`no_namespace_shadow`).
- A member carries a per-instance `__dict__`, where every other POOP value has `__slots__` (ADR 11): `enum` keeps a member's name and value there, and `enum.auto` its value. `tests/test_slots.py` exempts them, as it exempts the exception mirrors.
- `cloak` renames only the functions a class defines, not the ones a base in its MRO also holds: `enum.EnumType` copies the mixed-in type's `__repr__` into every enum class, and renaming it renamed `int.__repr__`.
- The decorators `unique`, `verify`, `member`, `nonmember` and `global_enum` are not mirrored, since `no_decorator` accepts only `property`, `classmethod` and `staticmethod` (ADR 18). Nor is the `boundary` class keyword, which `no_class_keyword` refuses (ADR 19); `IntFlag` keeps bits no member names, as Python's does.
- The sunder hooks, `_missing_`, `_generate_next_value_` and the rest, are unreachable, as every single-underscore name is (ADR 15).
