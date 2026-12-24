# 311. A subclass of a builtin prints as Python's does

Date: 2026-12-24

## Status

Accepted

Amends [51. A bare builtin name is the converter alias](0051-a-bare-builtin-name-is-the-converter-alias.md)

Amends [290. A class that writes only `__repr__` prints it](0290-a-class-that-writes-only-repr-prints-it.md)

## Context

Python writes the name of a subclass of `set`, `frozenset`, `bytearray`, `deque`, `Counter`, `OrderedDict`, `defaultdict`, `ChainMap`, `frozendict` and `Fraction` in its `repr`: `S({1})`. POOP wrote the builtin's, or for a `set` none.

A program's class over a builtin that writes `__str__` alone changed its `repr` too, since a wrapper's `repr` prints what its `str` does: `[N(1)]` for `class N(int)` printed what `__str__` answered, where Python prints `[1]`. One that writes `__repr__` alone did not change its `str`, where Python's `str(R(1))` reads it.

A constructor handed a subclass's instance answered it as it was: `str(T("a"))` never asked `T`'s `__str__`, and `tuple(point)` of a named tuple was still the named tuple.

## Decision

- Those containers and `Fraction` print the class's own name.
- A program's class over a builtin keeps the builtin's `repr` when it writes only `__str__`, and its `str` is its `repr` when it writes only `__repr__` over a builtin that has no `__str__` in Python: every one but `str`, `Decimal`, `Fraction`, the dates and the exceptions.
- `str`, `int`, `float`, `complex`, `bytes`, `tuple` and `frozenset` answer the argument itself only when it is of that very class, and convert a subclass's instance. `str` asks its `__str__`.

## Consequences

- A class over `Object` that writes only `__str__` still shows it for both (ADR 10), where Python's `repr` shows an address.
