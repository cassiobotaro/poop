# 305. An in-place operator changes its receiver

Date: 2026-12-24

## Status

Accepted

Amends [113. Collections is injected as the names a program imports from it](0113-collections-is-injected-as-the-names-a-program-imports-from-it.md)

## Context

In Python `b += x` on a mutable value changes the object, so another name for it sees the change, and it takes whatever the method behind it takes. Three of POOP's did not:

- `bytearray` had no `+=` or `*=`, so each made a new object and left the alias as it was.
- `deque += [2]` was refused, though Python's `+=` is `extend`; only `deque + deque` is limited to the kind.
- `dict |= [("b", 2)]` was refused, though Python's `|=` is `update`.

`bytes + memoryview` was refused as well.

## Decision

- `bytearray` answers `+=` with any byte-like value and `*=` with a count, in place.
- `deque += xs` takes any collection, and `dict |= x` and `ChainMap |= x` whatever `update` takes.
- `bytes` and `bytearray` concatenate a `memoryview`.
- An operand of another kind is refused as the operator refuses it: `deque does not understand #+= with an int`.

## Consequences

- An alias of the receiver sees every in-place operator, for every mutable type.
