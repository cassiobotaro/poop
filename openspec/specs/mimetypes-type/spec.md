# mimetypes-type Specification

## Purpose

`Mimetypes`, the injected class that mirrors Python's `mimetypes` module: what it answers and what it refuses.

## Requirements

### Requirement: Mimetypes is reachable and has no instances
`Mimetypes` SHALL be in scope in every program with no import, SHALL answer
`Mimetypes` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Mimetypes.name().print()`
- **THEN** it prints `Mimetypes`

#### Scenario: Instantiating it
- **WHEN** a program runs `Mimetypes()`
- **THEN** a `TypeError` is raised reading `Mimetypes has no instances — send its functions to the class, as in Mimetypes.guess_type("page.html")`

### Requirement: The functions answer what mimetypes answers
Every function of Python 3.15's `mimetypes.__all__` SHALL be a message of
`Mimetypes`, answering what `mimetypes` answers as a POOP value.

#### Scenario: Guessing a compressed archive
- **WHEN** a program runs `Mimetypes.guess_type("report.tar.gz").repr().print()`
- **THEN** it prints `('application/x-tar', 'gzip')`

#### Scenario: Teaching the table
- **WHEN** a program runs `Mimetypes.add_type("text/x-poop", ".poop")` and `Mimetypes.guess_extension("text/x-poop").print()`
- **THEN** it prints `.poop`

### Requirement: A wrong kind is refused
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int as a name
- **WHEN** a program runs `Mimetypes.guess_type(5)`
- **THEN** a `TypeError` is raised reading `#guess_type expects a str or a path, got an int`
