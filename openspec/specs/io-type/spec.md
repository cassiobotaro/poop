# io-type Specification

## Purpose

`Io`, the injected class that mirrors part of Python's `io` module: what it answers and what it refuses.

## Requirements

### Requirement: Io is reachable and has no instances
`Io` SHALL be in scope in every program with no import, SHALL answer
`Io` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Io.name().print()`
- **THEN** it prints `Io`

#### Scenario: Instantiating it
- **WHEN** a program runs `Io()`
- **THEN** a `TypeError` is raised reading `Io has no instances — send its functions to the class, as in Io.StringIO()`

### Requirement: A stream in memory is a file
`Io.StringIO` and `Io.BytesIO` SHALL answer a `File` kept in memory, which
answers `getvalue`.

#### Scenario: Writing text
- **WHEN** a program runs `s = Io.StringIO()`, `s.write("hi")` and `s.getvalue().print()`
- **THEN** it prints `hi`

#### Scenario: Reading bytes as text
- **WHEN** a program runs `Io.TextIOWrapper(Io.BytesIO(b"a\n"), encoding="utf-8").read().repr().print()`
- **THEN** it prints `'a\n'`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: Text where bytes go
- **WHEN** a program runs `Io.BytesIO("a")`
- **THEN** a `TypeError` is raised reading `#BytesIO expects bytes, got a str`

### Requirement: What is under a wrapper is the object it was given
`buffer` and `detach` of an `Io.TextIOWrapper` SHALL answer the object the
program built it from, and a detached wrapper SHALL refuse to be read.

#### Scenario: The bytes written as text
- **WHEN** a program runs `t = Io.TextIOWrapper(Io.BytesIO(), encoding="utf-8")`, `t.write("olá")` and `t.detach().getvalue().print()`
- **THEN** it prints `b'ol\xc3\xa1'`

#### Scenario: Reading a detached one
- **WHEN** a program runs `t.detach()` and then `t.read()`
- **THEN** a `ValueError` is raised reading `underlying buffer has been detached`
