# wave-type Specification

## Purpose

`Wave`, the injected class that mirrors Python's `wave` module: what it answers and what it refuses.

## Requirements

### Requirement: Wave is reachable and has no instances
`Wave` SHALL be in scope in every program with no import, SHALL answer `Wave`
to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Wave.name().print()`
- **THEN** it prints `Wave`

#### Scenario: Instantiating it
- **WHEN** a program runs `Wave()`
- **THEN** a `TypeError` is raised reading `Wave has no instances — send its functions to the class, as in Wave.open("tone.wav")`

### Requirement: A WAV file is read and written as wave does it
`Wave.open`, `Wave.Wave_read` and `Wave.Wave_write` SHALL answer a reader or a
writer that answers `wave`'s messages, as POOP values.

#### Scenario: A round trip in memory
- **WHEN** a program writes `b"xyz"` as one-channel, one-byte frames through `Wave.open(buffer, "wb")` over an `Io.BytesIO`, closes it, and reads three frames back through `Wave.open`
- **THEN** it prints `b'xyz'`

#### Scenario: A file wave cannot read
- **WHEN** a program runs `Wave.open(Io.BytesIO(b"0" * 12))`
- **THEN** a `Wave.Error` is raised reading `file does not start with RIFF id`

### Requirement: A wrong kind is refused
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int as the file
- **WHEN** a program runs `Wave.open(5)`
- **THEN** a `TypeError` is raised reading `#open expects a str, a path or a file opened as bytes, got an int`
