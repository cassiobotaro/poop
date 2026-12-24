# 290. A class that writes only `__repr__` prints it

Date: 2026-12-17

## Status

Accepted

Amends [52. Native-demanding protocol slots are adapted at class build](0052-native-demanding-protocol-slots-are-adapted-at-class-build.md)

Amended by [311. A subclass of a builtin prints as Python's does](0311-a-subclass-of-a-builtin-prints-as-python-s-does.md)

## Context

Python's `object.__str__` answers the object's `repr`, so a class that writes only `__repr__` prints what it wrote: `print(R())` and `print([R()])` show `R!`. POOP's root class writes its own `__str__`, which answers the class name in angle brackets, so the same class printed `<R>`, and a list of them `<R>` too. ADR 125 fixed this for a dataclass's generated `__repr__` alone.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements.

## Decision

- A program's class that writes `__repr__`, where the `__str__` it would inherit is the root class's, prints its `repr`: `obj.print()`, `str(obj)`, a template field and a collection that shows it.
- The `repr` is read at the call, as Python's is, so a subclass that writes its own `__repr__` prints that one.
- A `__str__` written by a class above it, a program's or the library's, such as `Exception`'s, still wins, as in Python.

## Consequences

- A Python class with only `__repr__` prints the same under POOP.
- A class that writes neither keeps printing `<R>`.
