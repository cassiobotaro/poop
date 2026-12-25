# 107. Bisect is an injected class mirroring the bisect module

Date: 2026-12-07

## Status

Accepted

Amended by [321. Bisect searches any sequence](0321-bisect-searches-any-sequence.md)

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. A POOP program that keeps a sorted list, or maps a score to a grade by its breakpoints, writes a binary search by hand, and `import bisect` is refused (ADR 9).

The project owner asked for `bisect` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `list` and `tuple` have no `bisect`, so the functions cannot be messages of the collections.

`bisect` searches any sequence in Python, and its `insort` functions change the `list` they are handed. A mirror that copied the elements out of the POOP `list` would leave the program's own `list` unchanged.

## Decision

`Bisect` is injected into every program beside the other injected classes. It has no instances.

Every name Python 3.15's `bisect` exports is a message of the class, under that name and with `bisect`'s parameters, `lo`, `hi` and a keyword-only `key` block:

- `bisect_left`, `bisect_right` and `bisect` take a POOP `list` or `tuple` and answer an `int`. They hand `bisect` the native `list` or `tuple` the collection keeps its elements in, so the search runs in CPython's own implementation.
- `insort_left`, `insort_right` and `insort` take a POOP `list`, insert into the native `list` behind it, and answer `None`. The program sees the insertion on its own `list`.
- `bisect` and `insort` are `bisect_right` and `insort_right` under a second name, as in Python, but each refusal names the message the program sent.

A `range`, a `str` or a `bytes` is not searched. Python's `bisect` takes them, but POOP's `list` and `tuple` are the sequences a program keeps arbitrary elements in order in, and the others are refused in POOP's words rather than with CPython's `object of type 'set' has no len()`, which names a builtin POOP bans.

Refusals follow ADR 38 and ADR 94: a wrong kind in POOP's words (`#bisect expects a list or a tuple, got a set`), a wrong value in `bisect`'s own sentence raised as the mirror (`ValueError: lo cannot be negative`). Elements are compared with `<`, so elements that do not order are refused as `list.sort` refuses them.

## Consequences

- `import bisect` is answered with `import is forbidden — bisect is already in scope as Bisect, as in Bisect.bisect([1, 3, 5], 4)`. The general sentence lists `Bisect` among the injected names.
- A program's own class named `Bisect` is refused as a shadow of an injected name.
- `bisect` has no `__all__`, so `tests/test_types/test_bisect.py` holds `Bisect` to the module's public names: a function a later Python adds fails it until `Bisect` answers it.
