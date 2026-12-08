# stat-type Specification

## Purpose

`Stat`, the injected class that mirrors Python's `stat` module: what it answers and what it refuses.

## Requirements

### Requirement: Stat is reachable and has no instances
`Stat` SHALL be in scope in every program with no import, SHALL answer
`Stat` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Stat.name().print()`
- **THEN** it prints `Stat`

#### Scenario: Instantiating it
- **WHEN** a program runs `Stat()`
- **THEN** a `TypeError` is raised reading `Stat has no instances — send its functions to the class, as in Stat.filemode(Path("a.txt").stat().st_mode)`

### Requirement: Every name of stat is mirrored
`Stat` SHALL hold every public name of Python's `stat` module: each constant
as an `int`, and each function as a message answering what Python's answers.

#### Scenario: A constant
- **WHEN** a program runs `Stat.S_IFDIR.print()`
- **THEN** it prints `16384`

#### Scenario: A mode is read
- **WHEN** a program runs `Stat.filemode(Stat.S_IFDIR | 0o755).print()`
- **THEN** it prints `drwxr-xr-x`

#### Scenario: A kind of file is tested
- **WHEN** a program runs `Stat.S_ISDIR(Stat.S_IFDIR).print()`
- **THEN** it prints `True`

### Requirement: Refusals are POOP's
A mode that is not an int SHALL be refused as a `TypeError` naming the
message, and a negative or too large one as an `OverflowError` naming it.

#### Scenario: A str mode
- **WHEN** a program runs `Stat.filemode("x")`
- **THEN** a `TypeError` is raised reading `#filemode's mode must be an int, got a str`

#### Scenario: A negative mode
- **WHEN** a program runs `Stat.S_IFMT(-1)`
- **THEN** an `OverflowError` is raised reading `#S_IFMT's mode must not be negative, got -1`
