# bz2-type Specification

## Purpose

`Bz2`, the injected class that mirrors Python's `bz2` module: what it answers and what it refuses.

## Requirements

### Requirement: Bz2 is reachable and has no instances
`Bz2` SHALL be in scope in every program with no import, SHALL answer `Bz2`
to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Bz2.name().print()`
- **THEN** it prints `Bz2`

#### Scenario: Instantiating it
- **WHEN** a program runs `Bz2()`
- **THEN** a `TypeError` is raised reading `Bz2 has no instances — send its functions to the class, as in Bz2.compress(b"data")`

### Requirement: Data is compressed as bz2 compresses it
`Bz2.compress`, `Bz2.decompress`, `Bz2.open` and the two streaming classes
SHALL answer what `bz2` answers, as POOP values; `open` SHALL answer a `File`.

#### Scenario: A round trip
- **WHEN** a program runs `Bz2.decompress(Bz2.compress(b"hello")).print()`
- **THEN** it prints `b'hello'`

#### Scenario: A stream it cannot read
- **WHEN** a program runs `Bz2.decompress(b"hello")`
- **THEN** an `OSError` is raised reading `Invalid data stream`

### Requirement: A wrong kind is refused
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: A str as data
- **WHEN** a program runs `Bz2.compress("x")`
- **THEN** a `TypeError` is raised reading `#compress expects bytes, got a str`
