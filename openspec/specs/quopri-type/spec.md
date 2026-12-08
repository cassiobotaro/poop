# quopri-type Specification

## Purpose

`Quopri`, the injected class that mirrors Python's `quopri` module: what it answers and what it refuses.

## Requirements

### Requirement: Quopri is reachable and has no instances
`Quopri` SHALL be in scope in every program with no import, SHALL answer
`Quopri` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Quopri.name().print()`
- **THEN** it prints `Quopri`

#### Scenario: Instantiating it
- **WHEN** a program runs `Quopri()`
- **THEN** a `TypeError` is raised reading `Quopri has no instances — send its functions to the class, as in Quopri.encodestring(b"a=b")`

### Requirement: Bytes are encoded as quopri does
`Quopri.encodestring` and `Quopri.decodestring` SHALL answer what Python's
answer, as a `bytes`.

#### Scenario: Encoding
- **WHEN** a program runs `Quopri.encodestring(b"a=b").print()`
- **THEN** it prints `b'a=3Db'`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: A str to encode
- **WHEN** a program runs `Quopri.encodestring("a")`
- **THEN** a `TypeError` is raised reading `#encodestring's s must be a bytes-like object, got a str`
