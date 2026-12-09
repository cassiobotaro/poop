## MODIFIED Requirements

### Requirement: A Timeout is checked where it is built and entered once
`Async.timeout` SHALL refuse a delay that is not a number or `None`, and a
`Timeout` SHALL refuse to be entered twice as CPython does.

#### Scenario: A delay of the wrong kind
- **WHEN** a program runs `Async.timeout("1")`
- **THEN** a `TypeError` is raised reading `#timeout expects a number or none, got a str`

#### Scenario: Entered twice
- **WHEN** an async method awaits two `AsyncWith`s over the same `Timeout`
- **THEN** a `RuntimeError` is raised reading `Timeout has already been entered`

#### Scenario: Entered synchronously
- **WHEN** a program runs `With(lambda: Async.timeout(1)).do(lambda t: t)`
- **THEN** a `TypeError` is raised reading `Timeout does not support the context manager protocol — it cannot be entered`
