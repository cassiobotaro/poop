# 288. An enum and a flag answer includes

Date: 2026-12-17

## Status

Accepted

Amends [103. Enum is injected as the six names a program imports from it](0103-enum-is-injected-as-the-six-names-a-program-imports-from-it.md)

## Context

`x in c` is refused with `in operator is forbidden — use col.includes(x) instead`, and every collection in the library answers `includes`. An enum class and a flag value answered the same question under another name, `contains`: `Color.contains(Color.RED)`, `flags.contains(Perm.R)`. A program that followed the refusal was told `Color does not understand #includes`. The enums of the mirrored modules, such as `HTTPStatus`, `Calendar.Day` and `Ssl.VerifyMode`, are built the same way and answered the same.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements.

## Decision

- An enum class answers `includes(x)`: whether `x` is a member, or a value one of the members holds, as `x in Color` is in Python.
- A flag value answers `includes(f)`: whether every bit of `f` is set, as `f in flags` is in Python. Anything but a flag of its class is refused with `#includes expects a Perm, got int`, a `TypeError`.
- `contains` stays and answers the same, so a program written against it keeps running.

## Consequences

- The message the `in` refusal names works on an enum as on any collection.
- Enums and flags answer two names for one question; the documentation uses `includes`.
