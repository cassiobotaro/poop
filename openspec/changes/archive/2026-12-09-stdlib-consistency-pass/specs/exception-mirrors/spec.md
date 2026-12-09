## MODIFIED Requirements

### Requirement: raise_from refuses anything but one exception or None
`raise_from` SHALL refuse a missing cause, more than one cause, a value that
is not an exception and an exception class, naming what it takes.

#### Scenario: A value
- **WHEN** a program runs `KeyError("outer").raise_from(5)`
- **THEN** a `TypeError` is raised reading `#raise_from takes an exception or none, got an int`

#### Scenario: A class
- **WHEN** a program runs `KeyError("outer").raise_from(ValueError)`
- **THEN** a `TypeError` is raised reading `#raise_from takes an exception or none, got the class ValueError`

#### Scenario: Nothing
- **WHEN** a program runs `KeyError("outer").raise_from()`
- **THEN** a `TypeError` is raised reading `#raise_from takes an exception or none, got nothing`

#### Scenario: Two causes
- **WHEN** a program runs `KeyError("outer").raise_from(ValueError("a"), ValueError("b"))`
- **THEN** a `TypeError` is raised reading `#raise_from takes an exception or none, got 2 arguments`
