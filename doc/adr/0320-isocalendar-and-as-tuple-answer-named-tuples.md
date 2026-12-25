# 320. isocalendar and as_tuple answer named tuples

Date: 2026-12-25

## Status

Accepted

Amends [97. Decimal is the decimal type and carries the decimal module](0097-decimal-is-the-decimal-type-and-carries-the-decimal-module.md)

## Context

ADR 97 made `Decimal.as_tuple` answer a plain tuple because POOP had no named tuple, and `Date.isocalendar` did the same for the same reason. ADR 113 has since injected `namedtuple`. ADR 286 makes any answer that differs from the mirrored module's a bug, and `Date(2024, 2, 29).isocalendar().year` answered `tuple does not understand #year`.

## Decision

We will answer a named tuple from both messages, built by `named_tuple_class` under Python's names: `IsoCalendarDate(year, week, weekday)` and `DecimalTuple(sign, digits, exponent)`.

`DecimalTuple` is not made an attribute of `Decimal`. `Decimal((0, (1, 1), -1))` already builds a value from a plain tuple.

## Consequences

The fields are read by name, and by position or by a block of three parameters as before. Both still equal a plain tuple of the same values.

A program that printed one of them sees the class name and the fields, as Python prints them, where it saw three values.
