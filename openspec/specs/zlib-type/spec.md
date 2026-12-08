# zlib-type Specification

## Purpose

`Zlib`, the injected class that mirrors Python's `zlib` module: its constants
as attributes, its functions as class-side messages, the `Compress` and
`Decompress` stream objects it answers, and what each refuses.

## Requirements

### Requirement: Zlib is injected and has no instances
`Zlib` SHALL be in scope in every program with no import, SHALL answer `Zlib`
to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Zlib is named
- **WHEN** a program runs `Zlib.name().print()`
- **THEN** it prints `Zlib`

#### Scenario: Zlib has no instances
- **WHEN** a program runs `Zlib()`
- **THEN** it fails with `TypeError: Zlib has no instances — send its functions to the class, as in Zlib.compress(b"data")`

### Requirement: Every public name of zlib is reachable on Zlib
`Zlib` SHALL answer every public name of Python 3.15's `zlib`: each constant
as an attribute, each function as a message with `zlib`'s parameters, and
`error` as an attribute.

#### Scenario: A constant is an attribute
- **WHEN** a program runs `Zlib.Z_BEST_COMPRESSION.print()`
- **THEN** it prints `9`

#### Scenario: Compress and decompress round-trip
- **WHEN** a program runs `Zlib.decompress(Zlib.compress(b"hello", 9)).print()`
- **THEN** it prints `b'hello'`

#### Scenario: A checksum is an int
- **WHEN** a program runs `Zlib.crc32(b"hello").print()`
- **THEN** it prints `907060870`

### Requirement: The stream objects mirror zlib's
`Zlib.compressobj` SHALL answer a `Compress` and `Zlib.decompressobj` a
`Decompress`, each answering `zlib`'s methods, and `Decompress` SHALL have
`eof`, `unused_data` and `unconsumed_tail` as read-only attributes. Neither
class SHALL be built directly.

#### Scenario: A stream round-trips
- **WHEN** a program runs `c = Zlib.compressobj()`, then `d = Zlib.decompressobj()` and `d.decompress(c.compress(b"ab") + c.flush() + b"rest").print()`
- **THEN** it prints `b'ab'`, `d.eof` is `True`, and `d.unused_data` is `b'rest'`

#### Scenario: An attribute cannot be assigned
- **WHEN** a program assigns `d.eof = True` on a `Decompress`
- **THEN** it fails with `AttributeError: Decompress computes #eof — it cannot be assigned`

### Requirement: Failures are raised as mirrors
A stream `zlib` cannot read SHALL raise `Zlib.error` with `zlib`'s sentence,
under `Exception`; a wrong kind of argument SHALL be refused in POOP's words.

#### Scenario: A corrupt stream
- **WHEN** a program runs `Try(lambda: Zlib.decompress(b"xx")).except_(Zlib.error, lambda e: e.message().print()).run()`
- **THEN** it prints `Error -3 while decompressing data: incorrect header check`

#### Scenario: Text where bytes are expected
- **WHEN** a program runs `Zlib.compress("text")`
- **THEN** it fails with `TypeError: #compress expects bytes, got a str`
