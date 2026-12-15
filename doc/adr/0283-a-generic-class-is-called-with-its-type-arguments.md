# 283. A generic class is called with its type arguments

Date: 2026-12-14

## Status

Accepted

Amends [275. Generic classes and type aliases are written as in Python](0275-generic-classes-and-type-aliases-are-written-as-in-python.md)

## Context

ADR 275 let a class's bases hold generic notation, `class IntStack(Stack[int])`, and kept every other subscript refused. Two gaps followed:

- `Box[int](3)`, Python's call of a generic class with explicit type arguments, was refused by `no_subscript`.
- A base is exempt because it is generic notation, but `no_subscript` reads the syntax, not the value: `class X(bases[0])` passed, and CPython refused it with `'list' object is not subscriptable`, where POOP reads a value with `at`.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements.

## Decision

- `no_subscript` lets a subscript with no slice in it be the function a call calls, as it lets one be a base.
- `GenericTransformer`, last in the pipeline, reads such a subscript, and a subscripted base, through `specialized(target, arguments)`. It answers `target[arguments]` when `target` is a class or a `typing` form, and refuses a POOP value with `no_subscript`'s own sentence, `subscript obj[key] is forbidden — use obj.at(key) instead`, as a `TypeError` when the line runs.
- Type arguments the pipeline built as a POOP tuple, `Pair[str, int]`, reach `typing` as Python's tuple.

## Consequences

- `Box[int](3)`, `Pair[str, int]("a", 1)` and `Stack[int]()` run as in Python.
- `class X(bases[0])` and `xs[0]()` are refused in POOP's words, but when the line runs rather than before the program starts, since only the value tells a class from a collection.
