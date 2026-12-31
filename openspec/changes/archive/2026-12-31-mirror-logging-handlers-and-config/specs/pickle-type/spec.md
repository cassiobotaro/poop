## ADDED Requirements

### Requirement: A LogRecord is written as Python writes one
`Pickle.dumps` SHALL write a `Logging.LogRecord` as the `logging.LogRecord`
Python writes, and `Pickle.loads` SHALL answer a `Logging.LogRecord` for one.

#### Scenario: A round trip
- **WHEN** a program runs `Pickle.loads(Pickle.dumps(Logging.makeLogRecord({"msg": "m %d", "args": (1,)}))).getMessage().print()`
- **THEN** it prints `m 1`
