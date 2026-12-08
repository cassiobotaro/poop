# plistlib-type Specification

## Purpose

`Plistlib`, the injected class that mirrors Python's `plistlib` module: what it answers and what it refuses.

## Requirements

### Requirement: Plistlib is reachable and has no instances
`Plistlib` SHALL be in scope in every program with no import, SHALL answer
`Plistlib` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Plistlib.name().print()`
- **THEN** it prints `Plistlib`

#### Scenario: Instantiating it
- **WHEN** a program runs `Plistlib()`
- **THEN** a `TypeError` is raised reading `Plistlib has no instances — send its functions to the class, as in Plistlib.loads(data)`

### Requirement: A property list crosses as POOP's values
`Plistlib.dumps` SHALL write POOP's values as Python's `plistlib` writes their
twins, and `Plistlib.loads` SHALL answer POOP's values.

#### Scenario: A round trip
- **WHEN** a program runs `Plistlib.loads(Plistlib.dumps({"a": [1, True]})).repr().print()`
- **THEN** it prints `{'a': [1, True]}`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message, and `plistlib`'s own failures SHALL keep their sentences.

#### Scenario: Not a property list
- **WHEN** a program runs `Plistlib.loads(b"nope")`
- **THEN** a `Plistlib.InvalidFileException` is raised reading `Invalid file`

#### Scenario: An int as a file
- **WHEN** a program runs `Plistlib.load(5)`
- **THEN** a `TypeError` is raised reading `#load's fp must be a file opened as bytes, got an int`
