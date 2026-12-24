# 294. BaseException and UnboundLocalError are mirrored, and IOError names OSError

Date: 2026-12-17

## Status

Accepted

Amends [34. Only the exceptions POOP can reach are mirrored](0034-only-the-exceptions-poop-can-reach-are-mirrored.md)

Amends [81. CancelledError is mirrored as a second root](0081-cancellederror-is-mirrored-as-a-second-root.md)

Amended by [298. An uncaught exception outside Exception is reported as any failure is](0298-an-uncaught-exception-outside-exception-is-reported-as-any-failure-is.md)

## Context

ADR 34 mirrors the exceptions a program can reach, and ADR 286 holds a mirror to answer as Python's module does. Four names Python programs write were refused with `'…' is a Python exception POOP does not mirror`:

- `UnboundLocalError`. Reading a method's local before its assignment raises it, so a program reaches it. A handler was told `NameError`, and `except_(UnboundLocalError, …)` could not be written.
- `BaseException`. `except_(BaseException, …)` is how a program catches what `except_(Exception, …)` lets through, `exit()` and Ctrl-C included, and `class Stop(BaseException)` is how it defines an exception that `except_(Exception, …)` does not stop. POOP's mirrors had five roots, `Exception`, `CancelledError`, `SystemExit`, `KeyboardInterrupt` and `BaseExceptionGroup`, with nothing over them.
- `IOError` and `EnvironmentError`. In Python both are the very class `OSError`, which POOP mirrors.

`GeneratorExit`, `SystemError` and `FloatingPointError` stay unmirrored. A program cannot catch `GeneratorExit`, since a `yield` cannot stand in a block a `Try` runs, and CPython raises the other two only on an interpreter fault or not at all.

## Decision

- `BaseException` is mirrored as the one root, as in CPython's tree. `Exception`, `CancelledError`, `SystemExit`, `KeyboardInterrupt` and `BaseExceptionGroup` sit under it, and its instance side is the one every mirror inherits.
- `UnboundLocalError` is mirrored under `NameError`.
- `IOError` and `EnvironmentError` name the `OSError` mirror, and are reserved as the mirror names are.
- An unmirrored native answers with its nearest mirrored ancestor, which is `BaseException` at worst, where it was `Exception`.

## Consequences

- `except_(BaseException, …)`, `except_(UnboundLocalError, …)` and `except_(IOError, …)` run as Python's `except` does.
- `IOError = 5` is refused as `ValueError = 5` is.
