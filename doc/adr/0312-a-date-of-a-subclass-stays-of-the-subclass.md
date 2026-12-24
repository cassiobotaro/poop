# 312. A date of a subclass stays of the subclass

Date: 2026-12-24

## Status

Accepted

Amends [101. datetime's types are injected under their own names](0101-datetime-types-are-injected-under-their-own-names.md)

## Context

Python answers a subclass's own class when an instance of one is moved or changed: for `class D(date)`, `D(2020, 1, 1) + timedelta(1)` and `.replace(day=2)` are each a `D`, built by calling `D` with the fields, and its `repr` is `D(2020, 1, 2)`. POOP answered a plain `Date` for each, `DateTime` for `astimezone`, and showed the base's name. What the subclass added was lost at the first sum.

## Decision

- `Date`, `Time` and `DateTime` answer an instance of the receiver's class from `replace`, `+` and `-` with a `TimeDelta`, and `astimezone`. `Copy.replace` sends `replace`.
- An instance of a subclass that writes `__init__` is built through it, called with the fields, wherever one is made: by these and by `today`, `now`, `fromisoformat` and the rest.
- A subclass's `repr` shows its own name, a `TimeDelta`'s included. `TimeDelta` arithmetic answers a `TimeDelta`, as Python's answers a `timedelta`.

## Consequences

- A subclass whose `__init__` does not take the fields in Python's order cannot be moved, as in Python.
