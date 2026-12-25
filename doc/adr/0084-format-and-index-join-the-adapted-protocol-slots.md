# 84. Format and index join the adapted protocol slots

Date: 2026-12-01

## Status

Accepted

Amends [52. Native-demanding protocol slots are adapted at class build](0052-native-demanding-protocol-slots-are-adapted-at-class-build.md)

Amended by [331. The conversion slots join the adapted protocol slots](0331-the-conversion-slots-join-the-adapted-protocol-slots.md)

## Context

ADR 52 adapted the five slots it found CPython reading and demanding a native from: `__str__`, `__repr__`, `__bool__`, `__hash__` and `__len__`. A class may define more slots than those, and CPython checks the answer of four of them.

`__format__` must answer a `str`, and CPython hands it the spec as a native `str`. A method written in POOP sent the spec `print` and was told `'str' object has no attribute 'print'`, and its `Str` answer was refused with `A.__format__() must return a str, not str`. `__index__` must answer an `int`, and an `Int` answer was refused with `A.__index__() must return an int, not int`. Neither slot could be satisfied from inside the language.

`__index__` was already meant to work. `an_int`, the guard behind the messages that take an integer, reads its argument through `operator.index`, which its docstring describes as "anything with an `__index__`". With an object whose `__index__` answers a native `2`, 27 of 37 sends that read an integer accepted it. The ten that did not are `+`, `<<` and `pow`, which CPython refuses for such an object as well, the five converter calls, `"{:d}".format(two)` and `two.hex()`. CPython deprecates an `__index__` that answers a `bool`.

The other two slots could be satisfied and were refused in CPython's words. `__iter__` answering a list read `A.__iter__() must return an iterator, not list`, and `__len__` answering `-1` read `__len__() should return >= 0`. Both name the slot, which ADR 44 forbids a diagnostic to do.

Three catch sites replaced any `TypeError` with a sentence of their own: `Object.format`, the template refusal behind `Str.format`, and the lookup guard in `poop/types/_at.py`.

## Decision

We will adapt `__format__` and `__index__` where the class is built, as ADR 52 adapts the first five. `__format__` receives the spec as a `Str` and its `Str` answer is unwrapped. `__index__` answers an `Int` or a `Boolean`, and CPython is handed an exact `int`. A wrong answer is refused by role: `A's format must be a str, got an int`, `A's index must be an int, got a str`.

We will refuse the two answers CPython checks beyond their kind by role as well. An `__iter__` whose answer is no iterator reads `A's iteration must be an iterator, got a list — send it #iter`, with the hint only when the answer understands `iter`. A negative `__len__` reads `A's length must not be negative, got -1` and stays a `ValueError`.

We will let a refusal POOP wrote pass through the three catch sites, which reword a native `TypeError` only.

We considered refusing `def __format__` and `def __index__` in `no_dunder_def` instead, so that neither could be written. `an_int` honours `__index__` on purpose, CPython honours both slots, and ADR 17 lists the protocol slots among those a class may define.

## Consequences

A class says how it is formatted and what integer it stands for, with POOP values. An object with `__index__` is accepted wherever `an_int` reads: as an index, a bound, a count or a width.

The converters still refuse it. `int(x)` answers `cannot convert A to int` for an object with `__index__` or `__int__`, where CPython converts. The conversion slots are left for a change of their own.

`A takes no format spec — only a number, a string or bytes does` stays the refusal for a class that defines no `__format__`. The sentence cannot name the slot, so it does not say a class may define one. `MIGRATION.md` lists the slots.

A `TypeError` raised inside a class's own `__format__` or `__index__` reaches the program as raised. Before, `A().format("z")` and `[1, 2, 3].at(A())` answered that the receiver takes no format spec, or that the argument is no index.

No library wrapper writes `__format__`, so the sweep that checks no wrapper's slot is adapted is empty for it. `tests/test_types/test_meta.py` names that exception.
