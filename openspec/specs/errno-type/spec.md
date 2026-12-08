# errno-type Specification

## Purpose

`Errno`, the injected class that mirrors Python's `errno` module: what it answers and what it refuses.

## Requirements

### Requirement: Errno is reachable and has no instances
`Errno` SHALL be in scope in every program with no import, SHALL answer
`Errno` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Errno.name().print()`
- **THEN** it prints `Errno`

#### Scenario: Instantiating it
- **WHEN** a program runs `Errno()`
- **THEN** a `TypeError` is raised reading `Errno has no instances — read its codes from the class, as in Errno.ENOENT`

### Requirement: Codes are errno's
Every code of the host's `errno` SHALL be an `Int` attribute of `Errno` with
the same value, and `Errno.errorcode` SHALL be a `Dict` equal to
`errno.errorcode`.

#### Scenario: A code
- **WHEN** a program runs `Errno.ENOENT.print()` on Linux
- **THEN** it prints `2`

#### Scenario: A code's name
- **WHEN** a program runs `Errno.errorcode.at(Errno.EACCES).print()`
- **THEN** it prints `EACCES`
