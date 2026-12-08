# Proposal

## Why

A POOP program can print but cannot log: `import logging` is refused (ADR 9),
so it has no levels, no named loggers and no handler that writes to a file or
to standard error. The project owner asked for Python's `logging` under the
rules set for `Math` (ADR 94) and ADR 115: constants and Python's attributes
are attributes, a message lives on a type only where Python has a method
there, and the rest is on the module object. `Logger`, `Handler` and
`Formatter` are POOP types, and `FileHandler` reaches the disk as `Path` does.

## What Changes

- **`Logging` is injected into every program** and has no instances.
- **Its functions are messages of the class**: `getLogger`, `basicConfig`,
  the level functions, `exception`, `log`, `disable`, `getLevelName`,
  `getLevelNamesMapping`, `addLevelName`, `makeLogRecord`,
  `getHandlerByName`, `getHandlerNames`, `shutdown`.
- **Its levels, `BASIC_FORMAT`, `root` and its classes are attributes**:
  `Logger`, `Handler`, `StreamHandler`, `FileHandler`, `NullHandler`,
  `Formatter`, `Filter`, `LogRecord`.
- **A program subclasses them as in Python**: `logging`'s machinery calls the
  program's `emit`, `format`, `formatTime` and `filter`. `addFilter` takes a
  block.
- **A record names the program's line and method**, and a logged exception
  shows the program's own frames in POOP's words.
- **Python's attributes are attributes**, assignable where a program assigns
  them in Python (`propagate`, `terminator`, `datefmt`, a record's fields).
- **`import logging` is told where logging is.**
- **New ADR 181.**
- **Docs**: `README.md` (a *Logging* section), `MIGRATION.md` (the import
  row, a `logging` section and a `Logging` reference), `AGENTS.md`.

## Capabilities

### New Capabilities
- `logging-type`: the injected `Logging` class and its types.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Logging`, and `import logging`
  names `Logging`.

## Impact

- Code: `poop/types/logging_.py`, `poop/transformers/logging_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_logging.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`, `tests/test_python_attributes.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0181-*.md`.

## Out of scope

- `LoggerAdapter` and `BufferingFormatter`, for a later change.
- `logging.handlers` and `logging.config`.
- `setLoggerClass`, `setLogRecordFactory` and their getters,
  `raiseExceptions`, `lastResort`, `captureWarnings`, and the deprecated
  `warn`.
