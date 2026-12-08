# 263. Sched is an injected class mirroring the sched module

Date: 2026-12-08

## Status

Accepted

## Context

A Python program that runs calls at set times, a reminder in ten seconds or the steps of a simulation in order, keeps them in a `sched.scheduler`. `import sched` is refused (ADR 9). The project owner asked for more modules under the rules set for `Math` and amended by ADR 115: the module is a class, what is an attribute in Python is an attribute in POOP, and a message lives on a POOP type only when Python has a method of that type behind it.

`sched.__all__` holds one name, `scheduler`. A scheduler is built from two functions, a clock (`time.monotonic` by default) and a wait (`time.sleep`). `enter` and `enterabs` queue a call, an action with its positional and keyword arguments, at a time relative to the clock or absolute, and answer the `sched.Event` that `cancel` takes back. `run` calls each action when the clock reaches its time, waiting through the wait function; without blocking it runs what is due and answers how long until the next event. `queue` is a property listing the events in run order; `timefunc` and `delayfunc` are attributes. `sched.Event` is a named tuple of six fields: `time`, `priority`, `sequence`, `action`, `argument` and `kwargs`. Events at the same time run by priority, lower first, then in the order they were queued.

A POOP program has no free functions: an action, a clock and a wait are blocks. `Time` already carries `time`'s `monotonic` and `sleep` (ADR 180).

## Decision

`Sched` is injected into every program beside the other mirrored names. It has no instances. `scheduler` and `Event` are its attributes.

- `Sched.scheduler(timefunc=None, delayfunc=None)` wraps the native scheduler, so the queue, its order and `run`'s loop are CPython's. A clock or a wait the program passes is a block; without one they are `Time.monotonic` and `Time.sleep`, and `timefunc` and `delayfunc` answer them as blocks.
- `enter`, `enterabs`, `cancel`, `empty`, `run` and `queue` keep Python's names and parameters. An action is a block, called with the POOP values in `argument`, any collection, and `kwargs`, a `dict` whose keys are `str`.
- A time, a delay, a priority and the clock's answer are numbers, an `int` or a `float`, crossed to the native so CPython compares and adds them. Python accepts any values that compare; POOP refuses the rest in its words, `#enter's delay must be a number, got a str`, instead of a comparison error from inside `run`.
- `Sched.Event` is a `tuple` of the six fields, each an attribute (ADR 115). It prints as `Sched.Event(time=…, priority=…, …)`. A program can build one, as in Python.
- `cancel` takes only an event; one that is not in the queue is `ValueError: #cancel's event is not in the queue`, where CPython reports `list.remove(x): x not in list`.
- `run(False)` answers the wait until the next event, or `none` when the queue is empty, as CPython does.

## Consequences

- `import sched` and `from sched import scheduler` are answered with `import is forbidden — sched is already in scope as Sched, as in Sched.scheduler()`. The general sentence lists `Sched` among the injected names.
- A program's own class named `Sched` is refused as a shadow of an injected name.
- A clock the program moves itself runs a simulated schedule with no real wait, as in Python.
- `run` blocks the program while it waits, as `Time.sleep` does; inside an async method it blocks the event loop too.
- A name a later Python adds to `sched.__all__`, or a method to `scheduler`, fails `tests/test_types/test_sched.py` until POOP answers it.
- A program that times its schedule with `Decimal` or `Fraction` values cannot: times are `int` or `float`.
