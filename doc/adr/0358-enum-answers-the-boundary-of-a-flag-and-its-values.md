# 358. Enum answers the boundary of a flag and its values

Date: 2026-12-30

## Status

Accepted

Amends [357. Enum answers unique, verify, member and nonmember](0357-enum-answers-unique-verify-member-and-nonmember.md)

## Context

ADR 357 gave `Enum` the names of the `enum` module that check an enum or mark its members, and left `FlagBoundary`, `show_flag_values` and `global_enum` unmirrored. The project owner asked for the known gaps to be filled, and ADR 286 makes them bugs unless a decision explains them. Two decisions explain a part of these:

- ADR 19 refuses every class keyword, so `class F(Flag, boundary=STRICT)` stays refused. ADR 275 kept that rule for `total=` of a `TypedDict`.
- `global_enum` binds each member as a global of the module. A POOP program binds its own names: `global` is refused by `no_global` and `globals()` by ADR 9, and ADR 166 left `gettext.install` out because it binds a name for the program.

Python takes `boundary` in a second place, the call that builds an enum: `Flag("F", "A B", boundary=CONFORM)`. No decision refuses that one.

## Decision

- `Enum.FlagBoundary` is a `StrEnum` of the four boundaries, and `Enum.STRICT`, `Enum.CONFORM`, `Enum.EJECT` and `Enum.KEEP` are its members.
- A call that builds an enum takes `boundary`, as Python's does. An ejected value is an `int`.
- `Enum.show_flag_values(value)` answers the powers of two a flag or an `int` is made of.
- The `boundary` class keyword stays refused, and `global_enum` stays out.

## Consequences

- A `class` statement gets a boundary from a base with no members, as in Python: `class Perm(Flag("Base", [], boundary=Enum.CONFORM))`.
- A program that used `@global_enum` binds the members it wants itself: `NORTH = Compass.NORTH`.
- `EnumType`, `EnumDict`, `ReprEnum` and the helpers `global_enum` is made of stay unmirrored.
