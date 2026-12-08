# zipfile-type Specification

## Purpose

`Zipfile`, the injected class that mirrors Python's `zipfile` module: what it answers and what it refuses.

## Requirements

### Requirement: Zipfile is reachable and has no instances
`Zipfile` SHALL be in scope in every program with no import, SHALL answer
`Zipfile` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Zipfile.name().print()`
- **THEN** it prints `Zipfile`

#### Scenario: Instantiating it
- **WHEN** a program runs `Zipfile()`
- **THEN** a `TypeError` is raised reading `Zipfile has no instances — send its functions to the class, as in Zipfile.ZipFile("a.zip")`

### Requirement: Archives are read and written as zipfile does
`Zipfile.ZipFile` SHALL answer a `ZipFile` with Python's methods, a member
opened SHALL be a `File`, and a member's info SHALL be a `ZipInfo`.

#### Scenario: Writing and reading back
- **WHEN** a program writes `readme.txt` with `writestr` inside `With(lambda: Zipfile.ZipFile("n.zip", "w"))` and runs `Zipfile.ZipFile("n.zip").read("readme.txt").print()`
- **THEN** it prints the bytes it wrote

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message, and `zipfile`'s own failures SHALL keep their sentences.

#### Scenario: An int as an archive
- **WHEN** a program runs `Zipfile.ZipFile(5)`
- **THEN** a `TypeError` is raised reading `#ZipFile expects a str, a path or a file, got an int`

#### Scenario: A file that is not an archive
- **WHEN** a program runs `Zipfile.ZipFile("a.txt")` on a text file
- **THEN** a `Zipfile.BadZipFile` is raised reading `File is not a zip file`

### Requirement: A ZipInfo's fields are assigned as Python's are
A `ZipInfo`'s fields and a `ZipFile`'s `comment` SHALL be assignable, and an
assignment of the wrong kind SHALL be refused as a `TypeError` naming the
field.

#### Scenario: Setting a date
- **WHEN** a program runs `info = Zipfile.ZipInfo("a.txt")`, then `info.date_time = [2024, 1, 2, 3, 4, 6]` and `info.date_time.at(0).print()`
- **THEN** it prints `2024`

#### Scenario: A field of the wrong kind
- **WHEN** a program runs `Zipfile.ZipInfo("a.txt").comment = "x"`
- **THEN** a `TypeError` is raised reading `#ZipInfo's comment expects bytes, got a str`
