# binascii-type Specification

## Purpose

`Binascii`, the injected class that mirrors Python's `binascii` module: what it answers and what it refuses.

## Requirements

### Requirement: Binascii is reachable and has no instances
`Binascii` SHALL be in scope in every program with no import, SHALL answer
`Binascii` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Binascii.name().print()`
- **THEN** it prints `Binascii`

#### Scenario: Instantiating it
- **WHEN** a program runs `Binascii()`
- **THEN** a `TypeError` is raised reading `Binascii has no instances — send its functions to the class, as in Binascii.hexlify(b"hi")`

### Requirement: Every binascii name is mirrored
Every public name of Python 3.15's `binascii` SHALL be an attribute or a
message of `Binascii`, answering what `binascii` answers as a POOP value.

#### Scenario: Hexadecimal with a separator
- **WHEN** a program runs `Binascii.hexlify(b"\x01\x02\x03", "-").print()`
- **THEN** it prints `b'01-02-03'`

#### Scenario: A checksum
- **WHEN** a program runs `Binascii.crc32(b"hello").print()`
- **THEN** it prints `907060870`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message and the argument, and a malformed encoding SHALL raise
`Binascii.Error` with `binascii`'s sentence.

#### Scenario: An int as data
- **WHEN** a program runs `Binascii.hexlify(5)`
- **THEN** a `TypeError` is raised reading `#hexlify's data must be a bytes-like object, got an int`

#### Scenario: A malformed hexadecimal string
- **WHEN** a program runs `Binascii.unhexlify("zz")`
- **THEN** a `Binascii.Error` is raised reading `Non-hexadecimal digit found`
