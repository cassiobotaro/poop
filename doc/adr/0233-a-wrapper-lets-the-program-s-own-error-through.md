# 233. A wrapper lets the program's own error through

Date: 2026-12-12

## Status

Accepted

Amends [43. A reachable failure is raised and reported as a mirror](0043-a-reachable-failure-is-raised-and-reported-as-a-mirror.md)

## Context

A wrapper in `poop/types/` catches what a native call raised and raises it again as a mirror, worded as POOP words it (ADR 43). The program's code runs inside many of those calls: a block the call takes, a method Python's protocol reaches, and a signal handler, which fires while the call waits. About sixty wrappers tested for that case, and two hundred and sixty handlers did not. A `class Bad(ValueError)` raised by a signal handler while `Time.sleep` waited reached the program as a plain `ValueError` with no cause, and a `PermissionError` raised while `Os.read` waited became an `AttributeError` about `#strerror`.

Python lets an error raised in a handler, a key function or a protocol method propagate as raised. A test on the error's class alone cannot tell it from a mirror POOP's own code raised one call down, which a wrapper above rewords on purpose: `#getint cannot read 'x' as an int` over the mirror `answer` raised for `int()`.

## Decision

A handler that raises an error of its own first hands the caught one to `reraise_programs_own` (`poop/types/_raised.py`). The helper raises it again, as it is, when its class is POOP's and a frame of the program's lies between the handler and the raise. A program's frame runs in the program's namespace, which holds its sources (`SOURCES`). An error with no such frame is POOP's own, or Python's, and the handler words it as before.

`tests/test_programs_own_errors.py` sweeps `poop/types/` for a handler that raises another error without the call. `unittest`'s `assertRaises` is exempt by name, since it catches the program's error to check it.

## Consequences

The program's own error reaches it with its class, its words and its cause, wherever its code ran inside a call. A handler written later is held to the rule by the sweep.

A handler that only returns a value, or swallows the error, is outside the sweep. One that did so for a program's error would still drop it.

The test walks the traceback, which costs one loop over a few frames, and only when an error is caught.
