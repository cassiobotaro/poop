# 257. Concurrent.futures runs blocks on threads and forked children

Date: 2026-12-13

## Status

Accepted

## Context

POOP runs a block on a thread through `Threading` (ADR 227) and in a forked child through `Multiprocessing` (ADRs 229 and 249), but a Python program that hands work to a pool and collects futures uses `concurrent.futures`, and `import concurrent.futures` was refused with the general sentence.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

`Concurrent` is an injected class mirroring the `concurrent` package, holding `futures`, a class mirroring `concurrent.futures`; `import concurrent` is refused in favour of it.

- A `ThreadPoolExecutor` is Python's own, running the program's blocks on its threads.
- A block cannot be pickled, so a `ProcessPoolExecutor` runs each call in a child forked for it, as `Multiprocessing.Pool` does: the child is a copy of the program, the block included, and sends back the answer, or the error, that POOP's pickle writes. At most `max_workers` children run at once. `mp_context` is the 'fork' context or none, and another is refused in POOP's words. A child that dies before it answers raises `BrokenProcessPool`, as in Python. The children are forked while the pool's threads wait on them, so CPython's warning about forking a process that has threads applies, as it does to Python's own pool on the 'fork' context.
- A `Future` stands for Python's, so `wait` and `as_completed` are Python's own, and what they answer is the program's futures. A block that raises raises again from `result`; `exception` answers the error as a handler receives it.
- `Executor` is a class a program subclasses: its `submit` is the subclass's, and `map` and `With` send it, as Python's do.
- `CancelledError`, `InvalidStateError`, `BrokenExecutor` and its two subclasses are mirrors of their own, and `TimeoutError` is the builtin, as in Python.
- `InterpreterPoolExecutor` stays out: it runs code in another interpreter, which a block cannot reach, as POOP leaves the interpreter's own machinery out everywhere.

## Consequences

A Python program that pools work and collects futures carries over to POOP with `Concurrent.futures`.
