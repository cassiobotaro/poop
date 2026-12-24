# 113. Collections is injected as the names a program imports from it

Date: 2026-12-08

## Status

Accepted

Amended by [301. A missing key asks __missing__, and a template asks its mapping](0301-a-missing-key-asks-missing-and-a-template-asks-its-mapping.md)

Amended by [305. An in-place operator changes its receiver](0305-an-in-place-operator-changes-its-receiver.md)

## Context

A POOP program has `list`, `dict`, `set` and `tuple`, and nothing for counting, for a queue with two ends, for a dict that fills itself, or for a tuple with named fields. `import collections` is refused (ADR 9). The project owner asked for Python's `collections` module.

ADR 103 settled the shape for a module a program uses by its classes: the names a Python program imports from it are injected under Python's spelling. `collections` is that kind of module. A Python program writes `from collections import Counter, deque`, never `collections.Counter`, so a `Collections` class holding them would be a spelling no Python program uses.

The module holds nine public names. `UserDict`, `UserList` and `UserString` exist because subclassing `dict`, `list` and `str` was once awkward in Python; a POOP program subclasses them directly (`class Stack(list)`), so the three would add names and no ability.

A named tuple's fields are properties in Python, and POOP turns a property into a message (ADR 39), as on `Fraction` and on `Statistics.linear_regression`'s answer. The project owner chose the attribute for a field instead, `p.x`, as Python reads it. The other data attributes of these types follow the same choice: `deque.maxlen`, `defaultdict.default_factory`, `ChainMap.maps` and `ChainMap.parents`.

Python spells a named tuple's helpers with a leading underscore so that they cannot collide with a field: `_make`, `_replace`, `_asdict`, `_fields`, `_field_defaults`. A single-underscore name is unreachable in POOP (ADR 15).

## Decision

`Counter`, `deque`, `defaultdict`, `OrderedDict`, `namedtuple` and `ChainMap` are injected into every program, under Python's spelling.

Each is a POOP collection. `Counter`, `defaultdict` and `OrderedDict` are `dict`s, `deque` is a sequence beside `list`, and `ChainMap` is a mapping, so every collection message (`do`, `map`, `filter`, `sorted`, `sum`, ...) and every `dict` or `list` message they share works on them. A class `namedtuple` builds is a `tuple`, and a program may subclass it.

The behavior is CPython's own wherever a native can carry it: a `deque` holds a native `collections.deque`, an `OrderedDict` a native `OrderedDict`, a `defaultdict` a native `defaultdict` over the program's factory, and a `ChainMap` reads through a native `ChainMap` of its mappings. A `Counter` keeps POOP counts and hands natives to a `collections.Counter` for each counting message, since a POOP `Int` does not add to a native `int`.

A named tuple's fields are attributes, `p.x`, and so are `maxlen`, `default_factory`, `maps` and `parents`. Every method stays a message.

A named tuple's helpers drop the underscore: `make`, `replace`, `asdict`, `fields` and `field_defaults`, the last two attributes as in Python. A field may not be named after one of them or after a message a tuple answers (`count`, `index`, `map`, `print`, ...): `namedtuple` refuses it with `Field names cannot hide a message of the named tuple: 'count'`, where Python lets the field hide the method.

`import collections` is answered with `import is forbidden — collections is already in scope as Counter, deque, defaultdict, OrderedDict, namedtuple and ChainMap, as in Counter("abracadabra")`.

## Consequences

- A program can no longer bind any of the six names (`no_namespace_shadow`), including a class of its own named `Counter`.
- `UserDict`, `UserList` and `UserString` are not mirrored, nor is `collections.abc`.
- `Counter`'s unary `+c` and `-c` are not mirrored; `c + Counter()` and `Counter() - c` answer the same counts.
- `dict | ChainMap` answers a `ChainMap`, as in Python: `Dict.__or__` declines a mapping whose class asks to answer the reflected operator.
- A `ChainMap` writes only to a `dict` in first place; a `frozendict` there is a `TypeError`, where Python would let a read-only mapping raise its own.
