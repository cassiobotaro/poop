# warnings-type Specification

## Purpose

`Warnings`, the injected class that mirrors Python's `warnings` module: what it answers and what it refuses.

## Requirements

### Requirement: Warnings is reachable and has no instances
`Warnings` SHALL be in scope in every program with no import, SHALL answer
`Warnings` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Warnings.name().print()`
- **THEN** it prints `Warnings`

#### Scenario: Instantiating it
- **WHEN** a program runs `Warnings()`
- **THEN** a `TypeError` is raised reading `Warnings has no instances — send its functions to the class, as in Warnings.warn("careful")`

### Requirement: A warning names the program's line
`Warnings.warn` SHALL show the warning on standard error naming the program's
file and line, with `UserWarning` as the default category, and `stacklevel`
SHALL count the program's own frames.

#### Scenario: A plain warning
- **WHEN** the program `prog.py` runs `Warnings.warn("careful")` on its second line
- **THEN** standard error holds `prog.py:2: UserWarning: careful` and the line `Warnings.warn("careful")`

#### Scenario: The caller's line
- **WHEN** a method warns with `stacklevel` `2` and is sent from line 4
- **THEN** the warning names line 4

#### Scenario: A program's own deprecation
- **WHEN** a program runs `Warnings.warn("old", DeprecationWarning)`
- **THEN** standard error holds `DeprecationWarning: old`

### Requirement: Filters decide what a warning does
`filterwarnings`, `simplefilter` and `resetwarnings` SHALL change Python's
filters, a filter on a mirror SHALL match Python's own class too, and the
action `error` SHALL raise the warning as its mirror.

#### Scenario: An error
- **WHEN** a program runs `Warnings.simplefilter("error")` and a `Try` over `Warnings.warn("boom")` prints the kind it catches as `UserWarning`
- **THEN** it prints `UserWarning`

#### Scenario: Ignored by message
- **WHEN** a program runs `Warnings.filterwarnings("ignore", "hu.*")` and warns `hush`
- **THEN** nothing is shown

### Requirement: catch_warnings restores the filters and records
`Warnings.catch_warnings` SHALL be a manager `With` enters, SHALL put the
filters back when the body ends, and with `record=True` SHALL hand the body a
`list` of the warnings raised inside instead of showing them.

#### Scenario: Recording
- **WHEN** a body entered with `catch_warnings(record=True, action="always")` warns `kept` as a `RuntimeWarning` and prints the first record's `category.name()` and `message.message()`
- **THEN** it prints `RuntimeWarning` and `kept`, and nothing is shown

### Requirement: The Warning tree is named as Python names it
`Warning` SHALL sit under `Exception`, and `UserWarning`, `DeprecationWarning`,
`PendingDeprecationWarning`, `SyntaxWarning`, `RuntimeWarning`,
`FutureWarning`, `ImportWarning`, `UnicodeWarning`, `BytesWarning`,
`ResourceWarning` and `EncodingWarning` under `Warning`.

#### Scenario: A subclass
- **WHEN** a program runs `UserWarning.is_subclass(Warning).print()`
- **THEN** it prints `True`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: A category that is not a warning
- **WHEN** a program runs `Warnings.warn("x", ValueError)`
- **THEN** a `TypeError` is raised reading `#warn's category must be a Warning class, got the class ValueError`
