# 315. A sum of numbers is added as Python's sum adds it

Date: 2026-12-25

## Status

Accepted

## Context

`col.sum()` stands for Python's `sum(col)`, and added its elements one `+` at a time. Python's does not: since 3.12 it carries the rounding error of floats along, and since 3.14 of complexes, so `sum([0.1, 0.2, 0.3])` is `0.6` and `sum([0.1] * 10)` is `1.0`. POOP answered `0.6000000000000001` and `0.9999999999999999`. It also started from the first element, for a collection of strings or lists to sum with no start, so `[True].sum()` was `True` where Python answers `1`.

## Decision

- Numbers are added by Python's `sum`, up to the first element it does not add itself. From there each `+` is sent, as Python does.
- A collection whose first element is a number starts from 0. One that starts with anything else still starts from that element, so `["a", "b"].sum()` is `ab`, where Python raises `TypeError`.

## Consequences

- A program that adds floats prints other last digits than it did, and the ones Python prints.
- `reduce(0.0, lambda a, b: a + b)` still adds one `+` at a time, as `functools.reduce` does.
