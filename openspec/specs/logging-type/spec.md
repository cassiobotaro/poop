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

### Requirement: Logging.handlers mirrors logging.handlers
`Logging.handlers` SHALL answer every handler `logging.handlers` defines except
`NTEventLogHandler`, `QueueListener` and the port constants, under Python's
names and parameters, and SHALL refuse to be instantiated.

#### Scenario: A file that rotates
- **WHEN** a program logs `one`, `two` and `three` through `Logging.handlers.RotatingFileHandler("app.log", maxBytes=10, backupCount=1)`
- **THEN** `app.log` holds `three` and `app.log.1` holds `one` and `two`

#### Scenario: Instantiating it
- **WHEN** a program runs `Logging.handlers()`
- **THEN** a `TypeError` is raised reading `Logging.handlers has no instances — build one of its handlers, as in Logging.handlers.RotatingFileHandler("app.log")`

### Requirement: A handler sends itself what a program overrides
A handler of `Logging.handlers` SHALL send itself the message a program's
subclass overrides wherever Python's sends its own, `shouldRollover`,
`makePickle` and `mapLogRecord` among them.

#### Scenario: A rotation the program decides
- **WHEN** a subclass of `RotatingFileHandler` answers `False` to `shouldRollover` and records past `maxBytes` are logged
- **THEN** no second file is written

### Requirement: Records cross a queue
`QueueHandler` SHALL put each record on any object that answers `put_nowait`
and `get`, and `QueueListener` SHALL hand them to its handlers on a thread of
its own, started and stopped by `With`. A failure on that thread SHALL reach
`Threading.excepthook`.

#### Scenario: What is no queue
- **WHEN** a program runs `Logging.handlers.QueueHandler([])`
- **THEN** a `TypeError` is raised reading `#QueueHandler's queue must be a queue, got a list`

### Requirement: Logging.config configures logging
`Logging.config` SHALL answer `dictConfig` and `fileConfig`, SHALL look a class
named by a text up among the names the program has in scope, by Python's name or
by POOP's, and SHALL import nothing.

#### Scenario: A class of the program
- **WHEN** a configuration's handler has `"class": "__main__.Shout"` and the program defines `class Shout(Logging.Handler)`
- **THEN** the handler is an instance of `Shout`

#### Scenario: A name out of scope
- **WHEN** a configuration's handler `h` has `"class": "app.Quiet"` and the program has no `app`
- **THEN** a `ValueError` is raised reading `Unable to configure handler 'h'`, caused by a `ValueError` reading `Cannot resolve 'app.Quiet': this program has no app in scope`

#### Scenario: An option that calls
- **WHEN** a program hands `fileConfig` a file whose handler has `args=(open('x'),)`
- **THEN** a `ValueError` is raised reading `cannot read "open('x')": an option holds literals and names in scope`
