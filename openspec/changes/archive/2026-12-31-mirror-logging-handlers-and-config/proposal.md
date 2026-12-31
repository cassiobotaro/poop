# Proposal

## Why

ADR 142 left `logging.handlers` and `logging.config` out. A POOP program could
not rotate its log, log through a queue or configure its logging from a file.
The project owner asked for both, first of the four deliveries chosen from the
survey of the modules POOP does not mirror.

## What Changes

- **`Logging.handlers`** answers every handler of `logging.handlers` that is
  not of Windows, `QueueListener` and the port constants.
- **`Logging.config`** answers `dictConfig` and `fileConfig`.
- **`Pickle` writes and reads a `LogRecord`**, which a `QueueHandler` over a
  `Multiprocessing.Queue` needs.
- **New ADRs 359 and 360**, which amend ADRs 142 and 168.
- **Docs**: `MIGRATION.md` and `doc/stdlib.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities
- `logging-type`: `Logging.handlers` and `Logging.config`.
- `pickle-type`: a `LogRecord` round-trips.

## Impact

- Code: `poop/types/logging_base.py` (the classes `logging_.py` held),
  `logging_.py`, `logging_handlers.py`, `logging_config.py`, `_scope.py` and
  `pickle_.py`.
- Tests: `tests/test_types/test_logging_handlers.py`, and five programs run in
  both languages in `tests/test_python_parity.py`.

## Out of scope

- `NTEventLogHandler`, which writes to the log of Windows.
- `listen` and `stopListening`, which apply any configuration sent to a port.
- `DictConfigurator`, `dictConfigClass` and the `Converting*` classes, the
  machinery of `dictConfig`.
- `BufferingFormatter`, which ADR 142 left for a later change.
