# 319. KeyboardInterrupt is mirrored and reported

Date: 2026-12-13

## Status

Accepted

Amends [34. Only the exceptions POOP can reach are mirrored](0034-only-the-exceptions-poop-can-reach-are-mirrored.md) and [311. Signal runs a block when a signal arrives](0311-signal-runs-a-block-when-a-signal-arrives.md)

## Context

Ctrl-C reaches a POOP program as it reaches a Python one: `Signal.default_int_handler`, Python's own, raises `KeyboardInterrupt`. The class was not mirrored, so a program could not name it. `Try(...).except_(KeyboardInterrupt, ...)` answered `NameError`, and a program had no way to tidy up when the user stopped it. Uncaught, the interrupt passed the executor, which reports only `Exception` and `CancelledError`, and typer's own handler ended the process with its `Aborted!` and status 1, with no traceback.

Python lets a program catch `KeyboardInterrupt`, outside `Exception`, and reports an uncaught one with its traceback, ending in the bare `KeyboardInterrupt`. It then ends the process by the signal itself, which a shell reads as status 130.

## Decision

`KeyboardInterrupt` is mirrored as a fourth root, under `BaseException` as in CPython, beside `CancelledError` and `SystemExit`. `except_(KeyboardInterrupt, …)` catches Ctrl-C and `except_(Exception, …)` does not, as in Python. `KeyboardInterrupt.raise_()` raises it.

Uncaught, it is reported as every uncaught failure is, with the program's frames, ending in `KeyboardInterrupt`, and `poop` exits 130 (`ExitCode.INTERRUPTED`). At the REPL an interrupt while an input runs is reported the same way, and the session goes on.

## Consequences

- A program catches Ctrl-C to tidy up, as a Python program does.
- A shell reads 130 from `poop` as it reads 130 from `python3`. A parent that runs `poop` with `subprocess` sees 130, where Python's process is ended by the signal and `subprocess` answers -2: POOP's exit goes through typer, which ends the process with a status.
