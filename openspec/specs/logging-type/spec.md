# logging-type Specification

## Purpose

`Logging`, the injected class that mirrors Python's `logging` module: its
functions as class-side messages, its levels and classes as attributes, the
POOP types a program builds and subclasses, and what each refuses.

## Requirements

### Requirement: Logging is reachable and has no instances
`Logging` SHALL be in scope in every program with no import, SHALL answer
`Logging` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Instantiating it
- **WHEN** a program runs `Logging()`
- **THEN** a `TypeError` is raised reading `Logging has no instances — send its functions to the class, as in Logging.getLogger("app")`

#### Scenario: Shadowing it
- **WHEN** a program contains `Logging = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: The module's names are messages or attributes of Logging
`Logging` SHALL answer every name in Python 3.15's `logging.__all__` except
`warn`, `setLoggerClass`, `getLoggerClass`, `setLogRecordFactory`,
`getLogRecordFactory`, `raiseExceptions`, `lastResort`, `captureWarnings` and
`BufferingFormatter`: functions as messages under the same
name and parameters, levels, `BASIC_FORMAT`, `root` and classes as attributes.

#### Scenario: A level
- **WHEN** a program runs `Logging.INFO.print()`
- **THEN** it prints `20`

#### Scenario: Logging through basicConfig
- **WHEN** a program runs `Logging.basicConfig(level=Logging.DEBUG, format="%(levelname)s %(message)s", force=True)` and then `Logging.getLogger("app").debug("x is %d", 5)`
- **THEN** standard error receives `DEBUG x is 5`

#### Scenario: The same logger
- **WHEN** a program runs `Logging.getLogger("app").is_identical(Logging.getLogger("app")).print()`
- **THEN** it prints `True`

### Requirement: A program subclasses logging's classes
A program's subclass of `Logging.Handler`, `Logging.Formatter` or
`Logging.Filter` SHALL have its `emit`, `format`, `formatTime` or `filter`
called by `logging` with a `LogRecord`, and `addFilter` SHALL take a block.

#### Scenario: A handler that defines emit
- **WHEN** a program defines `class Shout(Logging.Handler)` whose `emit(self, record)` prints `self.format(record).upper()`, adds it to a logger and logs `quiet`
- **THEN** it prints `QUIET`

#### Scenario: A block as a filter
- **WHEN** a handler is given `addFilter(lambda r: r.levelno >= Logging.ERROR)` and a warning and an error are logged through it
- **THEN** only the error is written

### Requirement: A record names the program
A record SHALL name the program's file, line and method, a block as
`<block>`, and a logged exception SHALL show the program's own frames and the
failure in POOP's words.

#### Scenario: The caller's line
- **WHEN** a method `run` on line 5 logs with the format `%(lineno)d %(funcName)s %(message)s`
- **THEN** the line written starts with `5 run`

#### Scenario: A logged exception
- **WHEN** a program runs `Try(lambda: 1 / 0).except_(ZeroDivisionError, lambda e: log.exception("failed")).run()`
- **THEN** the text written ends with `ZeroDivisionError: division by zero` and names no file under `poop/types`

### Requirement: Python's attributes are attributes
A logger's, handler's, formatter's, filter's and record's Python attributes
SHALL be POOP attributes, assignable where a program assigns them in Python.

#### Scenario: Propagation
- **WHEN** a program runs `log.propagate = False` and then `log.propagate.print()`
- **THEN** it prints `False`

#### Scenario: A FileHandler's file
- **WHEN** a program runs `Logging.FileHandler(Path("app.log"), mode="w")` and logs an error through it
- **THEN** `app.log` holds the formatted line

### Requirement: Refusals
A wrong kind of argument SHALL be refused in POOP's words and a wrong value in
`logging`'s sentence, raised as the mirror.

#### Scenario: A wrong kind
- **WHEN** a program runs `Logging.getLogger("t").setLevel([1])`
- **THEN** a `TypeError` is raised reading `#setLevel's level must be an int or a level name, got a list`

#### Scenario: A wrong value
- **WHEN** a program runs `Logging.getLogger("t").setLevel("LOUD")`
- **THEN** a `ValueError` is raised reading `Unknown level: 'LOUD'`

### Requirement: A LoggerAdapter adds to every message
`Logging.LoggerAdapter(logger, extra=None, merge_extra=False)` SHALL answer the
logging messages of a `Logger`, each handed to `process` and then to the logger
it holds. `process` SHALL put the adapter's `extra` in place of the call's, or
under it with `merge_extra=True`, and a subclass's `process` SHALL be the one
used.

#### Scenario: Its extra
- **WHEN** the format is `%(user)s %(message)s` and a program runs `Logging.LoggerAdapter(log, {"user": "ana"}).info("in")`
- **THEN** standard error receives `ana in`

#### Scenario: A subclass's process
- **WHEN** a subclass's `process` answers `("[" + self.extra.at("id") + "] " + msg, kwargs)` and its adapter, built with `{"id": "7"}`, logs `in`
- **THEN** the message logged is `[7] in`

#### Scenario: A process that answers something else
- **WHEN** a subclass's `process` answers `5` and its adapter logs a message
- **THEN** a `TypeError` is raised reading `#process must answer a (msg, kwargs) tuple, got an int`
