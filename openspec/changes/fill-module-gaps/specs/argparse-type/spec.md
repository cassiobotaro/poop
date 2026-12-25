## ADDED Requirements

### Requirement: A program's action is the one argparse runs
A subclass of `Argparse.Action` passed as `action=` SHALL be built with the
settings `argparse` works out and any other keyword `add_argument` was given,
and its `__call__` SHALL be sent the parser, the namespace, the values and the
option string, `None` for a positional. `add_argument` SHALL answer that
action, and an action's settings SHALL be read and assigned as attributes.

#### Scenario: An action that writes the namespace
- **WHEN** an action's `__call__` runs `namespace.set_attr(self.dest, values.upper())` and `["--name", "ana"]` is parsed
- **THEN** the namespace prints `Namespace(name='ANA')`

#### Scenario: An action that refuses the value
- **WHEN** a parser built with `exit_on_error=False` parses `x` and the action's `__call__` runs `Argparse.ArgumentError(self, "never").raise_()`
- **THEN** an `Argparse.ArgumentError` is raised reading `argument x: never`

#### Scenario: An action with no __call__
- **WHEN** `action=Argparse.Action` meets its argument
- **THEN** a `NotImplementedError` is raised reading `Action does nothing when its argument is met — a subclass defines the call`

## MODIFIED Requirements

### Requirement: The module's names are attributes of Argparse
`Argparse` SHALL answer every name in Python 3.15's `argparse.__all__` except
`FileType` as an attribute: its classes, exceptions, formatters and constants.

#### Scenario: A constant
- **WHEN** a program runs `Argparse.ONE_OR_MORE.print()`
- **THEN** it prints `+`
