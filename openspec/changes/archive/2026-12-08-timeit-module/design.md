# Design

The decision, its alternatives and its consequences are ADR 275
(`doc/adr/0275-timeit-is-an-injected-class-mirroring-the-timeit-module.md`). This file keeps what is specific to the change.

## 1. `Timeit` is built like `Sched`

`poop/types/timeit_.py` holds a `@final` class `Timeit(Object, name="Timeit")`
with `__slots__ = ()`, a `__new__` that refuses, `Timer` as an attribute and
`timeit`, `repeat` and `default_timer` as static methods.
`poop/transformers/timeit_.py` holds `NAMESPACE = {"Timeit": Timeit}`, added
to `_BINDING_SOURCES`, which also reserves the name against shadowing.

## 2. The timer wraps the native one

`Timer` holds a native `timeit.Timer` built with the program's blocks as the
callables CPython accepts for `stmt` and `setup`, and a bound method as the
clock: it calls the program's block, `Time.perf_counter` by default, and
crosses its answer to a native number. An absent `stmt` or `setup` is the
native `"pass"`, the only string that reaches CPython. `Timeit.timeit` and
`Timeit.repeat` build the timer with their own selector, so a refusal names
the message the program sent.

## 3. `import timeit`

`no_import`'s table of mirrored modules gains `timeit`, with its sentence.
