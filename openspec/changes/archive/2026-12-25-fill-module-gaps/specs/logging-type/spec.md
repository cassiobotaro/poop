## ADDED Requirements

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

## MODIFIED Requirements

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
