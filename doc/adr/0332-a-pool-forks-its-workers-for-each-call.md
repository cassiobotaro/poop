# 332. A pool forks its workers for each call

Date: 2026-12-13

## Status

Accepted

Amends [312. Multiprocessing runs a block in a forked process](0312-multiprocessing-runs-a-block-in-a-forked-process.md)

## Context

ADR 312 left `multiprocessing.Pool` out. Python's `Pool` starts its workers once and sends each task's function to them with CPython's pickler, and a block does not pickle: it is a function of the running program. A program that maps a block over a list with a pool, the most common use of `multiprocessing`, had no POOP form.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

- `Multiprocessing.Pool(processes=None, initializer=None, initargs=(), maxtasksperchild=None, context=None)` and a context's `Pool` build a pool, as Python's do.
- A pool forks its workers for each call, up to `processes` of them. A forked worker is a copy of the program, so it runs a block made after the pool was built. The call's arguments are dealt out in chunks, as Python's are, and each answer comes back as `Pickle.dumps` writes it.
- `map`, `starmap`, `apply`, `imap`, `imap_unordered`, `map_async`, `starmap_async` and `apply_async` answer as Python's do. An `_async` call answers an `ApplyResult` or a `MapResult` with `get`, `wait`, `ready` and `successful`, and runs its `callback` or `error_callback` before `get` answers.
- An error a worker raises is raised again in the program with its class and its arguments, so `Try(...).except_(ZeroDivisionError, …)` catches it. A worker that ends before it answers raises `ProcessError`.
- `close`, `terminate` and `join` answer as Python's do, and `With` terminates the pool when the body ends.
- A worker is named as Python's are, `ForkPoolWorker-1` and so on.
- A "spawn" or "forkserver" context is refused when the pool is built, as ADR 312 refuses such a process, since its workers would be sent the block pickled.

## Consequences

- The `initializer` runs in each worker before its first task, as in Python. A worker's own state does not last from one call to the next, since each call's workers are new; in Python it lasts until `maxtasksperchild` tasks have run.
- `maxtasksperchild` is checked and has no other effect.
- A call forks, so a pool's first answer comes after the fork, not before.
