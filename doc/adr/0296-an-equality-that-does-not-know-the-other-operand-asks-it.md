# 296. An equality that does not know the other operand asks it

Date: 2026-12-24

## Status

Accepted

Amends [32. Numeric equality follows CPython's numeric tower](0032-numeric-equality-follows-cpython-s-numeric-tower.md)

Amends [57. Comparison rules live in `__eq__`, symmetric across subclasses](0057-comparison-rules-live-in-eq-symmetric-across-subclasses.md)

## Context

ADR 32 says an `__eq__` answers `NotImplemented` for an operand outside its tower, so that Python's reflected comparison applies. The code answered `false`, which is final. `q == 1` ran the `__eq__` a program wrote for `q`, and `1 == q` was `False` without asking it. A `list`'s `includes`, `index`, `count` and `remove`, and a `dict`'s key lookup, compare the element first, so each missed `q` the same way. `1 != q` did not reach a `__ne__` either.

Answering `NotImplemented` for every foreign operand is not enough. When both sides decline, Python falls back to identity and answers its own `bool`, which answers no POOP message.

A value compared with a bare `object()` crashed: `"a" == object()` read the value `object()` does not hold, since a `str` is an instance of `object`.

## Decision

- Every `__eq__` in the library, a class's own included, answers a foreign operand through `unequal` (`poop/types/_unequal.py`). It answers `NotImplemented` when the operand's class answers `==` with a method a program wrote, and `false` otherwise.
- `!=` asks the other operand's `__ne__` first when a program wrote it and the receiver's class wrote no `__eq__`, as Python does. Otherwise it stays the flip of `==`.
- A value and a bare `object()` are unequal.

## Consequences

- `1 == q` and `q == 1` answer alike, and `xs.includes(q)` finds what `q in xs` finds in Python.
- An `__eq__` that reads `other.x` with no check fails for `1 == q` as it does for `q == 1`, as in Python.
- `==` between two objects of the library costs what it did.
