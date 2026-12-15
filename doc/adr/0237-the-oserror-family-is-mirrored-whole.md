# 237. The OSError family is mirrored whole

Date: 2026-12-13

## Status

Accepted

Amends [34. Only the exceptions POOP can reach are mirrored](0034-only-the-exceptions-poop-can-reach-are-mirrored.md)

## Context

ADR 34 mirrored only the exceptions a program could reach. Of the `OSError` subtree that was `TimeoutError` and the five a file operation of `Path` raises. Since then a program reaches other processes through `Os` and `Subprocess` and the network through `Urllib`, `Smtplib`, `Ftplib` and their neighbours, and CPython raises the rest of the family there: `ProcessLookupError` from `Os.kill`, `ChildProcessError` from `Os.waitpid`, `ConnectionRefusedError` from a refused connection, `BrokenPipeError` from a closed pipe. None had a mirror, so a handler saw `OSError` and a program could not write `except_(ProcessLookupError, …)`.

A caught `OSError` also refused `errno`, `strerror`, `filename` and `filename2`, which is how a Python program tells one failure from another.

## Decision

The whole `OSError` family is mirrored, each class where CPython's tree puts it: `BlockingIOError`, `ChildProcessError`, `ConnectionError` with `BrokenPipeError`, `ConnectionAbortedError`, `ConnectionRefusedError` and `ConnectionResetError` under it, `InterruptedError` and `ProcessLookupError`.

A caught or built `OSError` answers `errno`, `strerror`, `filename` and `filename2` as POOP values, and a `BlockingIOError` answers `characters_written`. The fields can be set, as Python's can. When POOP words a native failure its own way (`No such file or directory: 'in.txt'`, without `[Errno 2]`), it copies the native's fields onto the mirror it raises, so the sentence is POOP's and the fields are Python's.

`OSError(errno, strerror[, filename])` is built from POOP values and answers the subclass the number names, as Python's does: `OSError(2, "gone", "f.txt")` is a `FileNotFoundError` that prints `[Errno 2] gone: 'f.txt'`. One built from a single sentence prints that sentence.

On the class, `OSError.errno` is still refused, with a pointer to the caught error, since Python's answer there is a member descriptor.

## Consequences

- A program catches the one failure it expects and lets the others through, as a Python program does.
- `except_(OSError, …)` still catches every member, so a program written against the old tree runs unchanged; one that printed `e.kind()` now prints the narrower class.
