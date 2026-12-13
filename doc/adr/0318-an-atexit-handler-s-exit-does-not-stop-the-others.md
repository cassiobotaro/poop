# 318. An Atexit handler's exit does not stop the others

Date: 2026-12-13

## Status

Accepted

Amends [285. Atexit runs a program's handlers when the interpreter exits](0285-atexit-runs-a-program-s-handlers-when-the-interpreter-exits.md)

## Context

ADR 285 runs a program's `Atexit` handlers from one hook POOP gives Python's `atexit`, and reports a handler that fails while the others still run. The hook caught `Exception`, so a handler that called `exit()` raised a `SystemExit` past it: Python reported the hook itself as failed, and every handler registered before that one never ran. A Ctrl-C during a handler did the same with `KeyboardInterrupt`.

Python's `atexit` catches every exception a handler raises, `SystemExit` and `KeyboardInterrupt` included, reports it as `Exception ignored in atexit callback`, runs the remaining handlers, and leaves the process's status as it was.

## Decision

The hook catches every exception a handler raises, as Python's does. A `SystemExit` is reported as `Exception ignored in an Atexit handler: SystemExit: 3`, the other handlers run, and the program's status is not changed.

## Consequences

A handler that calls `exit()` no longer drops the handlers registered before it. A program cannot change its exit status from an `Atexit` handler, as in Python.
