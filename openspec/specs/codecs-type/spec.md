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

### Requirement: Text is coded with every codec Python has
`Codecs` SHALL encode and decode with every codec in Python's registry,
whole or in pieces, and SHALL refuse an unknown one as Python does.

#### Scenario: Decoding in pieces
- **WHEN** a program runs `d = Codecs.getincrementaldecoder("utf-8")()`, `d.decode(b"\xc3").repr().print()` and `d.decode(b"\xa9").print()`
- **THEN** it prints `''` and then `é`

#### Scenario: A codec that is not a text encoding
- **WHEN** a program runs `Codecs.encode("a", "rot13").print()`
- **THEN** it prints `n`

#### Scenario: An unknown encoding
- **WHEN** a program runs `Codecs.encode("a", "nope")`
- **THEN** a `LookupError` is raised reading `unknown encoding: nope`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int to encode
- **WHEN** a program runs `Codecs.encode(5)`
- **THEN** a `TypeError` is raised reading `#encode expects a str or bytes, got an int`
