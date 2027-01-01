# 340. An argument takes every kind Python takes

Date: 2026-12-26

## Status

Accepted

Amends [50. `MemoryView` is a one-dimensional byte view that answers `index` and `count`](0050-memoryview-is-a-one-dimensional-byte-view-that-answers-index-and-count.md)

Amends [142. Logging is an injected class mirroring the logging module](0142-logging-is-an-injected-class-mirroring-the-logging-module.md)

Amends [165. Locale is an injected class mirroring the locale module](0165-locale-is-an-injected-class-mirroring-the-locale-module.md)

Amends [247. Math and Statistics take decimals and fractions](0247-math-and-statistics-take-decimals-and-fractions.md)

Amends [250. A manager holds POOP values in a forked server](0250-a-manager-holds-poop-values-in-a-forked-server.md)

Amended by [350. A program's own object goes where Python asks only for messages](0350-a-program-s-own-object-goes-where-python-asks-only-for-messages.md)

## Context

A mirror checks an argument before Python sees it, to refuse a wrong kind in POOP's words (ADR 38). Many checks named the kinds of the example at hand, and so refused what Python takes: an `Array` or an `Mmap` where any buffer does, a `deque` or an iterator where the values are only walked, a `Fraction`, a `Decimal` or an object with a `__float__` where a number is read, a `ChainMap` where a mapping is.

## Decision

- A buffer is a `bytes`, a `bytearray`, a `memoryview`, an `Array` or an `Mmap`. One a function fills is the program's own, so `Os.readv` and `Socket.recv_into` write into it. A `memoryview` of an `Array` has the array's items, and `bytes(array)` its bytes.
- Where Python walks an argument, any collection or iterator goes. Where it indexes one, any sequence does. A `str` in the place of a list of `str`s is still refused, as ADR 119 has it.
- Any mapping goes for a mapping, unless Python asks for a `dict` itself.
- A real number is an `int`, a `float`, a `Fraction`, a `Decimal` or an object with a `__float__` or an `__index__`, wherever Python takes one. A number of seconds to wait is one everywhere: Python reads some in C, which takes all of these, and adds others to a `float`, which a `Decimal` refuses, and nothing in the call says which.
- A `bool` is still no number of seconds, and no part of a date.
- A managed list sorts by a class or a function of POOP's (`shared.sort(key=str)`), which its server finds by name. One a program writes is refused as before. `Copy.deepcopy` of a managed `list`, `dict` or `set` answers the value itself.

A `Row` without the column asked for raises an `IndexError`, `Counter | dict` answers a `dict`, a `Context` is walked as its variables, and `real`, `numerator`, `conjugate` and a `frozenset`'s `copy` answer the plain value for a subclass, all as Python does.

## Consequences

- `tests/test_arguments_of_every_kind.py` sends each call the same value as each kind, and compares wherever Python answers.
- The refusals that listed three kinds of bytes say `a bytes-like object`.
