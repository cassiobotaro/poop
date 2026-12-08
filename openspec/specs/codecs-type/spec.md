# codecs-type Specification

## Purpose

`Codecs`, the injected class that mirrors part of Python's `codecs` module: what it answers and what it refuses.

## Requirements

### Requirement: Codecs is reachable and has no instances
`Codecs` SHALL be in scope in every program with no import, SHALL answer
`Codecs` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Codecs.name().print()`
- **THEN** it prints `Codecs`

#### Scenario: Instantiating it
- **WHEN** a program runs `Codecs()`
- **THEN** a `TypeError` is raised reading `Codecs has no instances — send its functions to the class, as in Codecs.encode("olá", "utf-8")`

### Requirement: Text is coded over the four encodings
`Codecs` SHALL encode and decode over `utf-8`, `utf-16`, `latin-1` and
`ascii`, whole or in pieces, and SHALL refuse every other encoding as
`str.encode` refuses it.

#### Scenario: Decoding in pieces
- **WHEN** a program runs `d = Codecs.getincrementaldecoder("utf-8")()`, `d.decode(b"\xc3").repr().print()` and `d.decode(b"\xa9").print()`
- **THEN** it prints `''` and then `é`

#### Scenario: Another encoding
- **WHEN** a program runs `Codecs.encode("a", "rot13")`
- **THEN** a `ValueError` is raised reading `unknown encoding 'rot13' — POOP encodes utf-8, utf-16, latin-1 and ascii`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int to encode
- **WHEN** a program runs `Codecs.encode(5)`
- **THEN** a `TypeError` is raised reading `#encode expects a str, got an int`
