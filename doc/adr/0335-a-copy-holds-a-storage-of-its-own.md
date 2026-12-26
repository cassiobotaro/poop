# 335. A copy holds a storage of its own

Date: 2026-12-26

## Status

Accepted

Amends [147. Copy is an injected class mirroring the copy module](0147-copy-is-an-injected-class-mirroring-the-copy-module.md)

Amends [308. Pickle writes what a class reduces to](0308-pickle-writes-what-a-class-reduces-to.md)

## Context

A POOP object keeps its state in a native one: a `list` in a Python list, an `Element` in ElementTree's. `Copy.copy` ran Python's `copy` over the POOP object, which copied it slot by slot, so the copy and the original held the same native object. `ys = Copy.copy(xs)` followed by `ys.append(3)` changed `xs`. That held for `list`, `dict`, `set`, `bytearray`, `Array`, `deque`, `Counter`, `OrderedDict`, `defaultdict` and `ChainMap`, for a program's subclass of any of them, and for some fifteen classes of the modules, `Io.StringIO`, `Tarfile.TarInfo` and `Http.cookies.SimpleCookie` among them. `Copy.deepcopy` answered right. ADR 308 gave one class, `Random.Random`, a state of its own.

Three smaller faults came from the same place. An `Argparse.Namespace` could not be copied at all, since `copy` set the slot through the namespace's own refusal of names. A `Csv` dialect was refused by `deepcopy`. And a value that cannot change, a block, a `tuple`, a compiled `Pattern` or a `Logger`, was copied into another object or refused, where Python answers the value itself.

## Decision

- `Copy.copy` copies what a mirror holds, with Python's own `copy`, and then the attributes a program's class adds, which stay shared as in Python. `Copy.deepcopy` does the same with `deepcopy`. Both are in `poop/types/_copying.py`, for every class, and no mirror writes its own unless Python's class does.
- A mirror whose native value is its own copy is its own copy: a number, a `str`, a `tuple`, a block, a `Pattern`, a `Match`, a `Logger`.
- The copy of an object that overrides what Python sends itself asks its own overrides, not the original's.
- A class that defines `__reduce__` or `__reduce_ex__` is copied by it, and one that defines `__getstate__` or `__setstate__` through them, as before. A collection such a class extends keeps its items either way.
- What Python refuses to copy is refused: a `File` on the disk, a lock, any of `Itertools`'s.
- `tests/test_copies_stand_apart.py` copies one object of every mirror a program can make and checks that nothing the two still share can change. A new mirror is in it by being injected.

We considered a `__copy__` on each class, as ADR 308 did for one. The fault is in how a POOP object is built, and each class added later would have had it again.

## Consequences

- A program that changed a copy and read the change in the original no longer does.
- `Copy.copy(Re.compile("a"))` answers the pattern, and no longer raises `TypeError`.
