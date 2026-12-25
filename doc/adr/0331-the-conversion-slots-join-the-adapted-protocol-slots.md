# 331. The conversion slots join the adapted protocol slots

Date: 2026-12-25

## Status

Accepted

Amends [84. Format and index join the adapted protocol slots](0084-format-and-index-join-the-adapted-protocol-slots.md)

## Context

ADR 84 adapted `__format__` and `__index__` and left the conversion slots "for a change of their own". A class that defined `__int__`, `__float__`, `__complex__` or `__bytes__` was refused by the converter it was written for: `int(A())` answered `cannot convert A to int`, where Python converts. `"%d" % A()`, `b"%b" % A()`, `Math.sqrt(A())` and `Cmath.sqrt(A())` refused it too.

A subclass of a builtin was converted by the value it wraps, and its own slot was passed over with no error. With `class N(int)` whose `__int__` answers `9`, `int(N(1))` answered `1` and Python answers `9`.

ADR 286 makes a difference from Python that no record decided a bug.

Python does not ask in the same way everywhere. `float(x)` calls the `__float__` of a subclass of `float`, and `math.sqrt(x)` reads the value of that subclass without asking. `math.floor` asks a number for its `__floor__` before its `__float__`, and `math.log` reads an `int` as it is.

## Decision

We will adapt the four slots where the class is built, as ADR 84 adapts the two before them. A wrong answer is refused by role: `A's int value must be an int, got a str`, and likewise `float value`, `complex value` and `bytes value`. A `bool` from `__int__` stands for its integer, as one from `__index__` does.

We will ask the slots in Python's order, wherever Python asks them among the converters, `from_number`, `%`, `Math` and `Cmath`. One function, `slot_value` in `poop/types/_conversion.py`, does the asking, and only when the class nearest in the inheritance order to hold a slot is the program's.

We considered unwrapping the answer in each converter instead. CPython asks the slot itself from `math` and from `%`, and would have met a POOP value there.

We considered `hasattr(value, "__int__")` as the test. Every number POOP wraps has the slot for its own use, so an override could not be told from the builtin's.

We will keep refusing a `complex` given as a part of `complex(real, imag)`. Python answers and warns that the form is deprecated.

## Consequences

A class says what number or bytes it stands for, with POOP values.

A subclass of a builtin that overrides a slot changes its answer. A program that relied on `int(N(1))` passing the override over has to change.

`complex(x)`, both parts of `complex(real, imag)` and both `from_number` take a `Decimal` and a `Fraction`, which have a float value in Python as well.

The other mirrors that take a float, such as `Random` and `Colorsys`, still refuse a program's object with a `__float__`. Each has a guard with its own words, and they are left as they are.

A subclass of `str` that defines a conversion slot is printed by `%d` and `%f` and no longer by `%c`, which takes only a `str` itself. A subclass that defines `__str__` already behaved so.

`int`, `float` and `bytes` compare the class of their argument before they ask, so converting a plain value costs what it did. A conversion of any other wrapper costs about 0.2 microseconds more.
