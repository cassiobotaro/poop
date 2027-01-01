# 366. A mutable builtin's subclass starts empty

Date: 2026-12-31

## Status

Accepted

Amends [53. A builtin subclass constructs as the builtin does; a class refuses binary operators](0053-a-builtin-subclass-constructs-as-the-builtin-does-a-class-refuses-binary-operators.md)

## Context

ADR 53 gives a subclass with an `__init__` of its own its value "as CPython's `__new__` does", and implemented it by the shape of the call: one positional argument and no keywords was converted, and anything else left the empty value. CPython goes by the builtin. `list.__new__`, `dict.__new__`, `set.__new__` and `bytearray.__new__` ignore the arguments, and `int.__new__`, `str.__new__` and the other immutable ones read all of them.

So `class Board(list)` with `def __init__(self, size)` could not be built. `Board(3)` answered `cannot convert int to list` before its `__init__` ran. `Board([1, 2])` found two elements in `self` where Python finds none. `class Octal(int)` built from `("12", 8)`, and any subclass of an immutable builtin built from no argument, were refused.

## Decision

- A subclass of `list`, `dict`, `set` or `bytearray` with an `__init__` of its own starts empty, whatever it is given. Its `__init__` fills it, through `super().__init__(...)` or by its messages.
- A subclass of an immutable builtin is converted from every argument, positional and named. `float`, `tuple` and `frozenset` take no named argument, and leave one to the subclass's `__init__`, as CPython does.
- Arguments a `tuple` or a `frozenset` does not take leave it empty for `super().__init__` to fill, as ADR 53 has it. CPython refuses them, and a program there writes a `__new__`, which POOP has none of.

## Consequences

A program moved from Python builds its collections with the `__init__` it already has.

A subclass that relied on its one argument being converted without `super().__init__(...)` now starts empty, as it does in Python.
