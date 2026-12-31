# 142. Logging is an injected class mirroring the logging module

Date: 2026-12-08

## Status

Accepted

Amended by [212. A Logging brace field reads no attribute or item](0212-a-logging-brace-field-reads-no-attribute-or-item.md)

Amended by [317. What a mirror's object sends itself reaches the override](0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md)

Amended by [322. Logging answers LoggerAdapter](0322-logging-answers-loggeradapter.md)

Amended by [334. Every mirror's object sends itself what a program overrides](0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)

Amended by [338. A list an object keeps is the one it answers](0338-a-list-an-object-keeps-is-the-one-it-answers.md)

Amended by [339. A class body and a record hold what Python lets them hold](0339-a-class-body-and-a-record-hold-what-python-lets-them-hold.md)

Amended by [340. An argument takes every kind Python takes](0340-an-argument-takes-every-kind-python-takes.md)

Amended by [359. Logging holds handlers](0359-logging-holds-handlers.md)

Amended by [360. Logging.config finds what a text names in the program](0360-logging-config-finds-what-a-text-names-in-the-program.md)

## Context

A POOP program can print, but it cannot log: `import logging` is refused (ADR 9), so it has no levels, no named loggers, and no handler that sends a message to a file or to standard error. ADR 94 mirrored `math` as an injected class, and ADR 96 put `statistics`'s classes on its mirror as attributes. ADR 114 made what is an attribute in Python an attribute in POOP.

`logging` is mostly objects a program holds and configures: loggers, handlers, formatters, filters and records. A Python program also subclasses them: a handler that defines `emit`, a formatter that overrides `format`, a filter that overrides `filter`. `logging`'s own machinery calls those overrides, so a POOP object that only answered the same messages would never be called by it.

`logging` reads the caller's file, line and function off the stack, and prints a traceback for `exception`. Both would name POOP's own frames (`poop/types/...`) between the program's line and `logging`.

The project owner asked for `logging` under the rules set for `Math`: constants as attributes, a message on a type only where Python has a method there, and the rest on the module object. `FileHandler` may write to the disk as `Path` does (ADR 111).

## Decision

`Logging` is injected into every program beside the other injected classes. It has no instances.

- Its functions are messages of the class under `logging`'s names and parameters: `getLogger`, `basicConfig`, `debug`, `info`, `warning`, `error`, `critical`, `fatal`, `exception`, `log`, `disable`, `getLevelName`, `getLevelNamesMapping`, `addLevelName`, `makeLogRecord`, `getHandlerByName`, `getHandlerNames` and `shutdown`.
- Its levels and `BASIC_FORMAT` are attributes, and so are `root` and the classes `Logger`, `Handler`, `StreamHandler`, `FileHandler`, `NullHandler`, `Formatter`, `Filter` and `LogRecord`.
- Each POOP object wraps the native object `logging` keeps, and a native object answers the same POOP object every time: `Logging.getLogger("app")` is identical to itself, and `logger.handlers` answers the handlers the program added. `logging`'s own state is the program's process's, as in Python.
- A native handler, formatter or filter is a shim that hands the record, wrapped as a `LogRecord`, to the program's override of `emit`, `format`, `formatTime` or `filter` when the program's subclass defines one, and runs `logging`'s own method otherwise. `addFilter` also takes a block, as Python takes a callable.
- A logger finds the caller itself, past POOP's own frames and the standard library's, so `%(lineno)d` and `%(funcName)s` name the program's line and method; a block is named `<block>`, as in a traceback (ADR 93). A logged exception is the program's own frames and the failure in POOP's words, as an uncaught failure is reported, whichever formatter prints it.
- Python's attributes are attributes (ADR 114). They are assignable where a program assigns them in Python: `propagate` and `disabled` on a logger, `name` and `terminator` on a handler, `datefmt`, `default_time_format` and `default_msec_format` on a formatter, and every field of a record. `level`, `handlers`, `formatter` and the rest are read-only, set through the messages `logging` provides for them (`setLevel`, `addHandler`, `setFormatter`). A record's `extra` keys read as attributes.
- A stream is a `File` that `Path.open` answered, or absent for standard error. `FileHandler` and `basicConfig(filename=…)` take a `str` or a `Path` and write to the disk as `Path` does, with no sandbox.
- Left out: `warn` (deprecated), `setLoggerClass`, `getLoggerClass`, `setLogRecordFactory` and `getLogRecordFactory` (they replace `logging`'s machinery with a program's class or callable), `raiseExceptions` and `lastResort` (module state), `captureWarnings` (POOP has no `warnings`), and `LoggerAdapter` and `BufferingFormatter`, left for a later change. `logging.handlers` and `logging.config` are not mirrored.

Refusals follow ADR 38: a wrong kind in POOP's words (`#setLevel's level must be an int or a level name, got a list`), a wrong value in `logging`'s sentence raised as the mirror (`ValueError: Unknown level: 'LOUD'`). The base `Handler.emit` raises `NotImplementedError` with `logging`'s sentence.

## Consequences

- `import logging` is answered with `import is forbidden — logging is already in scope as Logging, as in Logging.getLogger("app")`. The general sentence lists `Logging`.
- `basicConfig` and `disable` change the process's logging, so in the REPL they last for the session, as in a Python REPL.
- A program writes files through `Logging.FileHandler` as well as through `Path`, with no guard.
- `tests/test_types/test_logging.py` holds `Logging` to `logging.__all__`: every name is answered or listed as left out, so a name a later Python adds fails it.
