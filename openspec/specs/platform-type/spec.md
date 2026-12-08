# platform-type Specification

## Purpose

Platform, the injected class mirroring Python's platform module.

## Requirements

### Requirement: Platform is reachable and has no instances
`Platform` SHALL be in scope in every program with no import, SHALL answer
`Platform` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Platform.name().print()`
- **THEN** it prints `Platform`

#### Scenario: Instantiating it
- **WHEN** a program runs `Platform()`
- **THEN** a `TypeError` is raised reading `Platform has no instances — send its functions to the class, as in Platform.system()`

### Requirement: The queries answer what platform answers
Each query SHALL answer what Python's `platform` answers, as POOP values.

#### Scenario: The system
- **WHEN** a program runs `Platform.system().print()` on Linux
- **THEN** it prints `Linux`

#### Scenario: uname
- **WHEN** a program runs `Platform.uname().len().print()`
- **THEN** it prints `6`

#### Scenario: The os-release file is the program's own copy
- **WHEN** a program changes a key of `Platform.freedesktop_os_release()`
- **THEN** the next `Platform.freedesktop_os_release()` answers the key as the file has it

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int for aliased
- **WHEN** a program runs `Platform.platform(1)`
- **THEN** a `TypeError` is raised reading `#platform's aliased must be a bool, got an int`
