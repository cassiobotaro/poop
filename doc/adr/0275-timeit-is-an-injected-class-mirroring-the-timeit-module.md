# 275. Timeit is an injected class mirroring the timeit module

Date: 2026-12-08

## Status

Accepted

## Context

A POOP program that wants to know how long a piece of code takes, or which of two ways is faster, can read `Time.perf_counter` before and after, but has no loop that runs the code many times with the garbage collector off, and `import timeit` is refused (ADR 9). The project owner asked for `timeit` under the rules set for `Math` (ADR 94).

`timeit.__all__` holds four names: `Timer`, `timeit`, `repeat` and `default_timer`. A `Timer` is built from a statement, a setup and a clock (`time.perf_counter`, which is `default_timer`), and answers `timeit(number)`, the seconds `number` runs took, `repeat(repeat, number)`, a list of such timings, `autorange(callback, target_time)`, which grows the number until one try takes at least `target_time`, and `print_exc`, which prints the traceback of an error raised while timing. `timeit.timeit` and `timeit.repeat` build a `Timer` and send it the message of the same name. The statement and the setup are either code in a string, compiled and run in `globals`, or a callable with no arguments.

Code in a string is `exec`, which POOP bans (ADR 9 and the builtins list): it would run Python, not POOP, outside every validator. A callable is the block POOP already has.

## Decision

`Timeit` is injected into every program beside the other injected classes. It has no instances. It is built as `Sched` is (ADR 263).

- `Timeit.Timer(stmt, setup, timer, globals)`, `Timeit.timeit(stmt, setup, timer, number, globals)` and `Timeit.repeat(stmt, setup, timer, repeat, number, globals)` keep Python's names, parameters and defaults: `number` is a million and `repeat` five.
- `stmt` and `setup` are blocks with no parameters; left out, they are Python's `pass`. A string is refused as any non-block is: `#timeit expects a block as its stmt, got a str — write .timeit(lambda: …)`.
- `globals` must be none: `#timeit's globals must be none — a block already sees its names`. It is there so a program written for Python is told why, instead of an unknown keyword.
- `timer` is a block that answers a number; left out, it is `Timeit.default_timer`, which is `Time.perf_counter`. A clock that answers anything else is refused while timing: `the timer must answer a number, got a str`.
- A `Timer` wraps the native one, so the loop, the disabled garbage collector and the subtraction are CPython's. `timeit` answers a `float`, `repeat` a `list` of `float`s, `autorange` a `tuple` of the number and the time. `autorange`'s callback is a block, called with the number and the time taken after each try.
- `number` and `repeat` are `int`s and `target_time` a number, each refused in POOP's words otherwise.
- `print_exc` is left out. It prints Python's traceback of the timing loop; with a block, an error reaches the program as itself, from `timeit` or `repeat`, and is caught with `Try`.

## Consequences

- `import timeit` and `from timeit import Timer` are answered with `import is forbidden — timeit is already in scope as Timeit, as in Timeit.timeit(lambda: 2 ** 10, number=1000)`. The general sentence lists `Timeit` among the injected names.
- A program's own class named `Timeit` is refused as a shadow of an injected name.
- What is timed includes the cost of sending a block, which a Python statement in a string does not pay; timings compare POOP code with POOP code, not with Python.
- With the default `number`, a block runs a million times: a slow block takes a long time, as in Python.
- The command line, `python -m timeit`, has no POOP form.
- `tests/test_types/test_timeit.py` holds `Timeit` to `timeit.__all__` and `Timer` to the native's methods minus `print_exc`: a name a later Python adds fails it until POOP answers it.
