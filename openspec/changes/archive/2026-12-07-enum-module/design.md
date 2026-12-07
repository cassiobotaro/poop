# Design

The decision, its alternatives and its consequences are ADR 103
(`doc/adr/0103-enum-is-injected-as-the-six-names-a-program-imports-from-it.md`).
This file keeps what is specific to the change.

## 1. One metaclass, two parents

`poop/types/enum_.py` defines `EnumType(PoopMeta, enum.EnumType)`.
`enum.EnumType.__prepare__` hands the class body `enum`'s namespace, which
records members as they are assigned. `PoopMeta.__new__` runs first and
writes back every entry, which that namespace refuses for a member name
(`'RED' already defined`); it now writes back only an entry it replaced.

`EnumType.__new__` rebuilds the namespace when a member value has to reach
`enum` as a native: a `Tuple` becomes a `tuple` of POOP elements, which `enum`
unpacks into the class's `__init__` (`EARTH = (5.97, 6.37)`), and a `Flag`'s
values become `int`s, which `enum`'s bit arithmetic and its
`isinstance(value, int)` tests need.

## 2. The bases

- `Enum(Object, enum.Enum)` and `Flag(Object, enum.Flag)`, sharing `name()`,
  `value()` and a `__dir__` that does not call `mro()`, which `PoopMeta`
  refuses. `str` and `repr` are `enum`'s `str`, `Color.RED`.
- `IntEnum(Int, Enum)`, `StrEnum(Str, Enum)` and `IntFlag(Int, Flag)` mix in
  the POOP type, so a member answers `+`, `upper()` and the rest, and prints as
  its value, as Python's do.
- `auto(Object, enum.auto)`, so the name answers POOP messages too.
- `_generate_next_value_` answers an `Int` for `Enum`, a lowered `Str` for
  `StrEnum`, and an `int` for `Flag`.
- `IntFlag._missing_` fills the `Int` slot of a combination `enum` builds with
  `int.__new__` semantics.

## 3. The class side

`EnumType` answers `len`, `list`, `iter`, `do`, `at`, `contains` and
`members` as `class_side` descriptors. `__call__` looks a member up by value,
raising the `ValueError` mirror, or, on a class with no members, builds one
from a name and a `str`, `list` or `dict` of members.

## 4. Injection

`poop/transformers/enum_.py` holds `NAMESPACE` with the six names, added to
`_BINDING_SOURCES`, which also reserves them against shadowing.
`no_import` answers `import enum` and `from enum import …` with
`import is forbidden — enum is already in scope as Enum, IntEnum, StrEnum,
Flag, IntFlag and auto, as in class Color(Enum)`.
