# tarfile-type Specification

## Purpose

`Tarfile`, the injected class that mirrors Python's `tarfile` module: what it answers and what it refuses.

## Requirements

### Requirement: Tarfile is reachable and has no instances
`Tarfile` SHALL be in scope in every program with no import, SHALL answer
`Tarfile` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Tarfile.name().print()`
- **THEN** it prints `Tarfile`

#### Scenario: Instantiating it
- **WHEN** a program runs `Tarfile()`
- **THEN** a `TypeError` is raised reading `Tarfile has no instances — send its functions to the class, as in Tarfile.open("a.tar.gz")`

### Requirement: Archives are read and written as tarfile does
`Tarfile.open` SHALL answer a `TarFile` with Python's methods, a member
extracted as a stream SHALL be a `File`, and a member's record SHALL be a
`TarInfo` whose fields are assigned as Python's are.

#### Scenario: Writing and reading back
- **WHEN** a program adds `site` inside `With(lambda: Tarfile.open("s.tar.gz", "w:gz"))` and runs `Tarfile.open("s.tar.gz").getnames().repr().print()`
- **THEN** it prints the names it added

#### Scenario: Filling in a record
- **WHEN** a program runs `info = Tarfile.TarInfo("a.txt")`, then `info.size = 5` and `info.size.print()`
- **THEN** it prints `5`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message, and `tarfile`'s own failures SHALL keep their sentences.

#### Scenario: An int as a file
- **WHEN** a program runs `Tarfile.open(fileobj=5)`
- **THEN** a `TypeError` is raised reading `#open expects a str, a path or a file, got an int`

#### Scenario: An unknown compression
- **WHEN** a program runs `Tarfile.open("x.tar", "w:nope")`
- **THEN** a `Tarfile.CompressionError` is raised reading `unknown compression type 'nope'`
