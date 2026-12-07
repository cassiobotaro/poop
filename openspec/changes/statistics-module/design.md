# Design

The decision, its alternatives and its consequences are ADR 96
(`doc/adr/0096-statistics-is-an-injected-class-mirroring-the-statistics-module.md`).
This file keeps what is specific to the change.

## 1. `Statistics` is built like `Math`

`poop/types/statistics_.py` holds a `@final` class
`Statistics(Object, name="Statistics")` with `__slots__ = ()`, a `__new__`
that refuses, and its functions as `@staticmethod`s.
`poop/transformers/statistics_.py` holds `NAMESPACE = {"Statistics":
Statistics}`, added to `_BINDING_SOURCES`, which also reserves the name
against shadowing.

## 2. Arguments

Data is any POOP collection (`a_collection`). The numeric functions guard each
element with `a_number(real=True)`, so a `str` among the data is refused before
`statistics` sees it, where CPython would answer `can't convert type 'str' to
numerator/denominator`. `mode` and `multimode` take any elements, crossed
with `to_python`. `median_low` and `median_high` do too, and reword CPython's
`'<' not supported between instances of …` as `#median_low expects elements
that can be ordered among themselves`. Optional numbers (`mu`, `xbar`,
`weights`) accept `None` as absent. String options (`kernel`, `method`) take a
`str` only.

## 3. Answers

Each answer crosses through `to_poop`, so `mean([1, 2, 3])` is an `Int` and
`quantiles` a `List`. `linear_regression` answers a `LinearRegression`, a
`Tuple` subclass with `slope()` and `intercept()` and Python's repr.
`kde` and `kde_random` answer a `Block` over a closure that guards its
argument and answers a `Float`.

## 4. `StatisticsError`

Built with `PoopExcMeta` from the `ValueError` mirror and the native
`statistics.StatisticsError`, with `_native` set, and registered in
`NATIVE_TO_POOP`. It is not added to `MIRRORS`, whose keys are the names a
program writes bare; it is an attribute of `Statistics`. One helper,
`answer`, calls a `statistics` function and raises the mirror of
`StatisticsError`, `ValueError`, `OverflowError` or `ZeroDivisionError` with
the same sentence.

## 5. `NormalDist`

`poop/types/normal_dist.py` wraps a native `statistics.NormalDist`. The
constructor guards `mu` and `sigma`; `from_samples` is a class-side message.
Python's read-only properties are messages. Arithmetic coerces a number
through `_num_value` and answers `NotImplemented` for anything else, so
`d + "a"` is refused as `1 + "a"` is.

## 6. `import statistics`

`no_import` holds a table of the mirrored modules (`math`, `statistics`) with
the class each is in scope as and a send to show, and composes the sentence
from it.
