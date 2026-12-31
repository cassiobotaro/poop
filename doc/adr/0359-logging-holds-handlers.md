# 359. Logging holds handlers

Date: 2026-12-31

## Status

Accepted

Amends [142. Logging is an injected class mirroring the logging module](0142-logging-is-an-injected-class-mirroring-the-logging-module.md)

Amends [168. Pickle is an injected class mirroring part of the pickle module](0168-pickle-is-an-injected-class-mirroring-part-of-the-pickle-module.md)

## Context

ADR 142 left `logging.handlers` out. A POOP program could write a log to a file and never change that file, so a program that runs for months had to rotate its log by hand, and one that logs from many threads or processes had to write its own queue. ADR 286 closed the list of mirrored modules, and a new one enters only when the project owner asks for it. The project owner asked for `logging.handlers`.

Python's handlers send themselves much more than a plain one does: `emit` asks `shouldRollover`, which decides whether `doRollover` runs, which asks `rotation_filename` and `rotate`. A program changes a handler by overriding one of them.

## Decision

`Logging.handlers` is a class held by `Logging`, as `Urllib.parse` is held by `Urllib`. It answers every handler of `logging.handlers`, `QueueListener` and the port constants, under Python's names and parameters.

- Each handler wraps Python's, as `Logging.FileHandler` does, and extends the POOP class Python's extends. What a program's subclass overrides, `shouldRollover`, `makePickle`, `mapLogRecord`, `enqueue` and the rest, is what is sent (ADR 317).
- `namer` and `rotator` take a block, or a method of a subclass.
- A queue is any object that answers `put_nowait` and `get`. It holds the program's records, so a program that takes one out by itself gets a `LogRecord`. `QueueListener` runs in `With`, and a failure on its thread reaches `Threading.excepthook`.
- `Pickle` writes a `LogRecord` as Python writes its own, and reads one back. A `QueueHandler` over a `Multiprocessing.Queue` sends its records to another process, so it needs this.
- `NTEventLogHandler` is left out: it writes to the log of Windows through a package outside the standard library.

`Logging`'s own classes live in `poop/types/logging_base.py`, which `logging_handlers.py` extends and `logging_.py` puts on `Logging`.

## Consequences

`import logging.handlers` is refused with the sentence that names `Logging`.

A name a later Python adds to `logging.handlers` fails `tests/test_types/test_logging_handlers.py` until `Logging.handlers` answers it.

A record sent by a `SocketHandler` is Python's own pickle, so a Python server reads what a POOP program logs, and the other way around.
