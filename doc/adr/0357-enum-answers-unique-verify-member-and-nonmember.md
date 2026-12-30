# 357. Enum answers unique, verify, member and nonmember

Date: 2026-12-30

## Status

Accepted

Amends [103. Enum is injected as the six names a program imports from it](0103-enum-is-injected-as-the-six-names-a-program-imports-from-it.md)

Amended by [358. Enum answers the boundary of a flag and its values](0358-enum-answers-the-boundary-of-a-flag-and-its-values.md)

## Context

ADR 103 left the decorators `unique`, `verify`, `member` and `nonmember` out because a class took no decorator. ADR 259 made any expression one, and left the four unmirrored until a program asked for them. ADR 286 makes what a mirror lacks and Python's module has a bug, and the project owner asked for the known gaps to be filled.

ADR 103 injects `enum`'s names bare. A name injected bare can be bound by no program (`no_namespace_shadow`), and `member`, `unique` and `verify` are words a program uses for its own variables and parameters. A program that binds one of them today would stop running.

## Decision

`Enum` answers for the module, as Python writes the names after `import enum`: `@Enum.unique` for `@enum.unique`.

- `Enum.unique`, `Enum.verify`, `Enum.member` and `Enum.nonmember` do what Python's do, with its sentences.
- `Enum.EnumCheck` is a `StrEnum` of the three checks, and `Enum.UNIQUE`, `Enum.CONTINUOUS` and `Enum.NAMED_FLAGS` are its members.
- Only `Enum` answers them. `Color.unique` and `Flag.verify` are not understood, as in Python, and an enum may have a member called `member`.
- A method or a lambda that `Enum.member` makes a member has a block for its value.

Two alternatives were weighed. Injecting the names bare, as `auto` is, reserves seven more words. A second injected class for the module, `Enums`, has no Python name behind it, which is why ADR 103 did not take it.

## Consequences

- `from enum import unique` has no bare twin: the program writes `Enum.unique`.
- `unique` and `verify` handed something that is no enum refuse it in POOP's words, with the class of error Python raises.
- `global_enum`, `show_flag_values`, `FlagBoundary` and the rest of the module stay unmirrored. The `boundary` class keyword is still refused (ADR 19).
