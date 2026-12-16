# 96. Statistics is an injected class mirroring the statistics module

Date: 2026-12-07

## Status

Accepted

Amended by [114. A Python attribute is an attribute](0114-a-python-attribute-is-an-attribute.md)

Amended by [247. Math and Statistics take decimals and fractions](0247-math-and-statistics-take-decimals-and-fractions.md)

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and ADR 95 did the same for `random` as `Random`; every other module is its own decision. A POOP program that wants a mean, a median or a standard deviation writes it by hand (`examples/idiomatic/statistics.py` did, and answered the upper middle element as the median), and `import statistics` is refused (ADR 9).

The project owner asked for `statistics` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `list` and `tuple` have no `mean` or `median`, so the functions cannot be messages of the collections.

`statistics` holds more than functions. `NormalDist` is a class whose instances answer methods and arithmetic, `StatisticsError` is the `ValueError` subclass the module raises, `linear_regression` answers a named tuple and `kde` and `kde_random` answer functions.

## Decision

`Statistics` is injected into every program beside `Try`, `With`, `Async`, `AsyncWith`, `Math` and `Random`. It has no instances.

Every name in Python 3.15's `statistics.__all__` is reachable on it under that name:

- The twenty functions are messages of the class, with `statistics`'s parameters: `Statistics.mean([1, 2, 3])`, `Statistics.quantiles(data, n=10)`. Data is any POOP collection. The numeric functions take real numbers; `mode`, `multimode`, `median_low` and `median_high` take any elements, as Python's do.
- Each answers `statistics`'s value as a POOP value: `mean([1, 2, 3])` is the `int` `2`, `quantiles` a `list` of `float`s.
- `linear_regression` answers a `LinearRegression`, a `tuple` of two `float`s, as Python's named tuple is. Its fields are messages, `fit.slope()` and `fit.intercept()`, as every POOP value's fields are (`range(3).start()`).
- `kde` answers a block of one argument and `kde_random` a block of none, as Python answers functions.
- `Statistics.NormalDist` is a POOP class: `Statistics.NormalDist(100, 15)`, `Statistics.NormalDist.from_samples(data)`. Its methods are messages under Python's names, its five properties are messages (`d.mean()`), and it answers `+`, `-`, `*`, `/` and `==` as Python's does. Unary minus is `negated()`, as on the numbers.
- `Statistics.StatisticsError` is the exception mirror of `statistics.StatisticsError`, built under the `ValueError` mirror, so `except_(ValueError, …)` catches it as `except ValueError` does. It is reached through `Statistics` alone, not as a bare name.

Refusals follow ADR 38 and ADR 94: a wrong kind in POOP's words (`#mean expects a real number, got a str`), a wrong value in `statistics`'s own sentence raised as the mirror (`StatisticsError: mean requires at least one data point`).

## Consequences

- POOP mirrors three stdlib modules. ADR 9's ban on `import` stands for the rest, and each other module is its own decision.
- `import statistics` is answered with `import is forbidden — statistics is already in scope as Statistics, as in Statistics.mean([1, 2, 3])`. The general sentence lists `Statistics` among the injected names.
- A program's own class named `Statistics` is refused as a shadow of an injected name. `examples/idiomatic/statistics.py` renamed its class to `Report` and now uses `Statistics`.
- A name a later Python adds to `statistics.__all__` fails `tests/test_types/test_statistics.py` until `Statistics` answers it.
- `Fraction` and `Decimal` data, which Python's `statistics` accepts, do not exist in POOP, so they are not mirrored.
