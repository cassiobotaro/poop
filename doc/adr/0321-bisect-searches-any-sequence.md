# 321. Bisect searches any sequence

Date: 2026-12-25

## Status

Accepted

Amends [107. Bisect is an injected class mirroring the bisect module](0107-bisect-is-an-injected-class-mirroring-the-bisect-module.md)

## Context

ADR 107 let `Bisect` search a `list` or a `tuple` and refused a `range`, a `str`, a `deque` and a program's own class. Python's `bisect` asks its argument for `__len__` and `__getitem__`, and `insort` sends it `insert`, so it takes all four. ADR 286 makes a refusal Python's module would not give a bug.

A search over a sequence worked out as it is read is what `bisect` is often used for: `bisect(Squares(), 50, 0, 100)` finds a boundary without building a list.

POOP's own collections do not define `__getitem__`: `at` replaces it (`no_subscript`). A mapping answers `at` too, by key.

## Decision

We will search any object that answers `at` by position, and insert into any of those that answers `insert`.

- A `list` or a `tuple` still hands over its native elements. Anything else, a subclass of either included, is sent `len`, `at` and `insert`, so the `__getitem__` a program writes is the one read, as in Python.
- `len` is sent only when `hi` is absent, as CPython does.
- A set, a mapping and an object with no `at` are refused with `#bisect expects a sequence, got a set`, and one with no `insert` with `#insort expects a sequence that answers insert, got a tuple`. Both stay a `TypeError`. Python raises an `AttributeError` for the second, naming a method call.

## Consequences

The sentence `expects a list or a tuple` is gone.

An index past the end, with a `hi` larger than the sequence, is refused in the sequence's own words: `range has no element at 4 — it has 3 elements`.

Python answers `0` for an empty set or an empty mapping, which it never reads. POOP refuses both.
