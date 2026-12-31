## ADDED Requirements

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
