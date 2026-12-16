# 266. Exception groups are mirrored and Try catches parts of one

Date: 2026-12-13

## Status

Accepted

Amends [9. A validator is activated only with its substitute, except definitive bans](0009-a-validator-is-activated-only-with-its-substitute-except-definitive-bans.md)

Amends [34. Only the exceptions POOP can reach are mirrored](0034-only-the-exceptions-poop-can-reach-are-mirrored.md)

## Context

ADR 9 made `try/except*` a definitive ban, on the ground of ADR 34: groups come from `asyncio.TaskGroup` and from concurrency, POOP had neither, so no program could meet a group it did not build itself. POOP now runs concurrent work (`Concurrent.futures`, the `multiprocessing` mirrors), and the rule for this round is that POOP refuses nothing Python allows beyond introspection and interpreter internals. A program builds, raises and catches groups in Python, so it does in POOP.

## Decision

- `BaseExceptionGroup` is mirrored as a root under `BaseException`, and `ExceptionGroup` under it, as in CPython's tree. `ExceptionGroup("boom", [ValueError("a")])` builds one; `BaseExceptionGroup` answers an `ExceptionGroup` when every member is an `Exception`, as Python's does.
- A group answers `exceptions` (a `Tuple` of its members, each a caught `Error`), `split(kind)` (a `Tuple` of the matching part and the rest, `none` for an empty one), `subgroup(kind)` and `derive(exceptions)`. `kind` is a class, a tuple of classes, or a block handed each member as an `Error`.
- `Try(block).except_star(kind, handler)` is `except*`. The group is split clause by clause before any handler runs; each handler is handed its part as a group; what no clause took is raised again as a group; a lone exception that matches is handed over in a group of one; a lone exception no clause matches is raised again as itself. Failures the handlers raise are gathered into one group with the rest. A Try answers the value of the last handler that fired.
- A Try cannot mix `except_` and `except_star`, and `except_star` refuses a group class, as Python refuses both.
- `try/except*` is refused as `try` is, naming `Try(block).except_star(ExcType, handler).run()`.
- An uncaught group is reported with each member on an indented line under it, a nested group indented again.

## Consequences

- A Python program's `except*` has a one-to-one spelling.
- `try/except*` leaves the list of definitive bans in ADR 9.
- `asyncio.TaskGroup`, when it is mirrored, raises a group a program can already catch.
