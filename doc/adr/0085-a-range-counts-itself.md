# 85. A range counts itself

Date: 2026-12-01

## Status

Accepted

## Context

`Range.len` asked CPython for the length of the native `range` it stands for. CPython's `len` answers a C integer, and for a range with more elements than `sys.maxsize` it raises `OverflowError: Python int too large to convert to C ssize_t`. `range(10**30).len()` answered that sentence.

Two more things went through the same call. `Range` defined `__len__` and no `__bool__`, so CPython read its truth off the length: `bool(range(10**30))` and `range(10**30).not_()` raised too, where CPython's own `range` answers `True`. The refusal of an index past the end counts the elements to say how many there are, so `range(10**30).at(10**31)` failed while composing its sentence.

CPython's `range` answers its truth, its first and its last element exactly at any size. Only its length is bounded, by the type of `len`'s answer. POOP's `len` answers an `Int`, which has no bound.

## Decision

We will count a range by arithmetic on its first element, its last element and its step. `len()` answers that count as an `Int` for a range of any size, the refusal of an index past the end uses the same count, and `Range` gains a `__bool__` that asks the native range.

We considered keeping CPython's failure and giving it a POOP sentence. The failure is a limit of CPython's `len`, which its own sentence names, and POOP's `len` is a message that answers an `Int`. A POOP sentence for it would refuse to state a number the range can compute.

## Consequences

`range(10**30).len()` answers `1000000000000000000000000000000`. A program that relied on the `OverflowError` no longer gets one.

`len()` answers where CPython's `len(range(10**30))` fails, so here POOP does not do what CPython does.

`Range.__len__` still raises past `sys.maxsize`. The slot is CPython's and must answer a C integer. Nothing in `poop/` reads a range's length through it, and a program cannot call it.

A message that walks every element of such a range, `sorted()` or `list(...)`, still does not finish.
