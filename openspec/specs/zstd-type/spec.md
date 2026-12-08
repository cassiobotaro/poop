# zstd-type Specification

## Purpose

Zstd, the injected class that mirrors Python's compression.zstd module.

## Requirements

### Requirement: Zstd is reachable and has no instances
`Zstd` SHALL be in scope in every program with no import, SHALL answer `Zstd`
to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Zstd.name().print()`
- **THEN** it prints `Zstd`

#### Scenario: Instantiating it
- **WHEN** a program runs `Zstd()`
- **THEN** a `TypeError` is raised reading `Zstd has no instances — send its functions to the class, as in Zstd.compress(b"data")`

### Requirement: Data is compressed as compression.zstd compresses it
`Zstd`'s functions, its streaming classes and `ZstdDict` SHALL answer what
`compression.zstd` answers, as POOP values; `open` SHALL answer a `File`; an
`options` argument SHALL be a `dict` keyed by the parameter enums.

#### Scenario: A round trip
- **WHEN** a program runs `Zstd.decompress(Zstd.compress(b"hello")).print()`
- **THEN** it prints `b'hello'`

#### Scenario: Options keyed by a parameter
- **WHEN** a program runs `Zstd.decompress(Zstd.compress(b"hi", options={Zstd.CompressionParameter.strategy: Zstd.Strategy.fast})).print()`
- **THEN** it prints `b'hi'`

#### Scenario: A parameter's bounds
- **WHEN** a program runs `Zstd.CompressionParameter.window_log.bounds().print()`
- **THEN** it prints `10 31`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message, and a stream zstd cannot read SHALL raise `Zstd.ZstdError` with
zstd's sentence.

#### Scenario: Text where bytes are expected
- **WHEN** a program runs `Zstd.compress("x")`
- **THEN** a `TypeError` is raised reading `#compress expects bytes, got a str`

#### Scenario: A stream zstd cannot read
- **WHEN** a program runs `Zstd.decompress(b"nope")`
- **THEN** a `Zstd.ZstdError` is raised reading `Unable to decompress Zstandard data: Unknown frame descriptor`
