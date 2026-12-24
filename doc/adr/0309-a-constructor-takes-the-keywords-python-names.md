# 309. A constructor takes the keywords Python names

Date: 2026-12-24

## Status

Accepted

Amends [69. A constructor call is read by its converter at run time](0069-a-constructor-call-is-read-by-its-converter-at-run-time.md)

## Context

`int("101", base=2)`, `bytes("a", encoding="utf-8")`, `complex(real=1, imag=2)` and `enumerate(xs, start=1)` were refused with `int takes no keyword arguments`, though each converter took the same values by position. The last is how most programs write it. Only `str` took Python's keywords, since ADR 69.

## Decision

`int`, `bytes`, `bytearray`, `complex`, `enumerate`, `memoryview` and `str` take the keywords Python's constructors name, and no other. A keyword Python does not name is refused by its name, and a value given by position and by name with `complex was given 'real' twice`.

`list`, `tuple`, `set`, `frozenset`, `float`, `bool`, `range`, `slice` and `object` take none in Python, and still take none.

## Consequences

- `complex(imag=2)` answers `2j`.
- A program's `class N(int)` takes `N("101", base=2)`.
