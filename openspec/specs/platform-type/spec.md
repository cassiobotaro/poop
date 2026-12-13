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

### Requirement: architecture and libc_ver read a binary
`Platform.architecture` and `Platform.libc_ver` SHALL answer what
`platform.architecture` and `platform.libc_ver` answer, reading the
interpreter's binary unless a `str` or a `Path` names another.

#### Scenario: The interpreter's architecture
- **WHEN** a program runs `Platform.architecture().repr().print()` on a 64-bit Linux
- **THEN** it prints `('64bit', 'ELF')`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: A str for aliased
- **WHEN** a program runs `Platform.platform("yes")`
- **THEN** a `TypeError` is raised reading `#platform's aliased must be a bool, got a str`
