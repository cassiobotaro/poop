# atexit-type Specification

## Purpose

Atexit, the injected class mirroring Python's atexit module, whose blocks run when the interpreter exits.

## Requirements

### Requirement: Atexit is reachable and has no instances
`Atexit` SHALL be in scope in every program with no import, SHALL answer
`Atexit` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Instantiating it
- **WHEN** a program runs `Atexit()`
- **THEN** a `TypeError` is raised reading `Atexit has no instances — send its functions to the class, as in Atexit.register(lambda: "bye".print())`

### Requirement: Blocks run when the interpreter exits
The blocks registered SHALL run when the interpreter exits, last registered
first, with the arguments given to `register`, after the report of an error
that ended the program.

#### Scenario: Two blocks
- **WHEN** a program registers a block printing `saved`, then one printing `bye, ` and its argument with `"Ana"`, and prints `working`
- **THEN** it prints `working`, `bye, Ana` and `saved`

#### Scenario: A program that fails
- **WHEN** a program registers a block printing `bye` and then divides by zero
- **THEN** the report of the `ZeroDivisionError` is written and `bye` is printed

### Requirement: A failing block is reported
A block that raises SHALL be reported on standard error and SHALL NOT stop the
others.

#### Scenario: A block that raises
- **WHEN** a registered block raises `ValueError("boom")`
- **THEN** standard error reads `Exception ignored in an Atexit handler: ValueError: boom`

#### Scenario: A block that exits
- **WHEN** a registered block calls `exit(3)` and an earlier-registered block prints `first`
- **THEN** standard error reads `Exception ignored in an Atexit handler: SystemExit: 3`, `first` is printed, and the program's status is unchanged
