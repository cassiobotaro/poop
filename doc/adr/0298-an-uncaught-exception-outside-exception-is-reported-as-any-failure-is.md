# 298. An uncaught exception outside Exception is reported as any failure is

Date: 2026-12-24

## Status

Accepted

Amends [294. BaseException and UnboundLocalError are mirrored, and IOError names OSError](0294-baseexception-and-unboundlocalerror-are-mirrored-and-ioerror-names-oserror.md)

## Context

ADR 294 lets a program define `class Stop(BaseException)` and raise `BaseException` itself. The executor reported what derives from `Exception`, and `CancelledError` beside it. An uncaught `Stop` went past it: Python printed its own traceback, with the interpreter's frames in it, `poop` exited 1, the code of an unreadable file, and at the REPL the session ended. A `BaseExceptionGroup` holding a `KeyboardInterrupt` did the same.

## Decision

The executor reports every exception that reaches it. `SystemExit`, `KeyboardInterrupt` and the recursion limit keep what they do; any other is reported with the program's traceback, and `poop` exits 4.

## Consequences

- An uncaught `Stop` ends a program as an uncaught `ValueError` does, and leaves the REPL's prompt standing.
