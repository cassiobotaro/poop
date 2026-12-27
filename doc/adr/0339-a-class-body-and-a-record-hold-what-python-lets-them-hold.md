# 339. A class body and a record hold what Python lets them hold

Date: 2026-12-26

## Status

Accepted

Amends [11. `__slots__` on every POOP class, mixins included](0011-slots-on-every-poop-class-mixins-included.md)

Amends [142. Logging is an injected class mirroring the logging module](0142-logging-is-an-injected-class-mirroring-the-logging-module.md)

Amends [332. A session sends itself what a program's class overrides](0332-a-session-sends-itself-what-a-program-s-class-overrides.md)

## Context

ADR 332 made the settings of a session read what a program's class writes. Logging was left out: `terminator = ""` in a `StreamHandler`, or `default_msec_format = None` in a `Formatter`, was ignored in silence. A plain value under the name of any other attribute stood in front of it for good, so `width = 5` in a `TextWrapper` answered 5 even for an object made with `width=9`, where Python's object keeps its own.

A `LogRecord` refused `record.ip = "10.0.0.1"`, which is how Python's documentation adds a field to a format through a filter.

## Decision

- The settings of `Logging`'s handlers and formatters are read as ADR 332's are.
- A plain value a program's class writes under an attribute's name answers for the objects that do not hold one of their own, as in Python. Whether an object holds its own is asked of the Python object behind it. A mirror written in POOP names those of its attributes in `_kept_on_the_object`.
- A `LogRecord` takes any attribute, which a format reads, and `exc_info` takes a caught exception or `None`. It is the one value ADR 11's rule leaves out, because its Python one exists to be added to.

## Consequences

- `tests/test_class_body_settings.py` writes every attribute of every mirror in a class body of each language and compares what an object answers.
- The native class that reads a program's settings is built once for each of the program's classes, so making an object costs what it did.
