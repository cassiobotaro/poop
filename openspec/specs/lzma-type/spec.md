# lzma-type Specification

## Purpose

`Lzma`, the injected class that mirrors Python's `lzma` module: what it answers and what it refuses.

## Requirements

### Requirement: Lzma is reachable and has no instances
`Lzma` SHALL be in scope in every program with no import, SHALL answer `Lzma`
to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Lzma.name().print()`
- **THEN** it prints `Lzma`

#### Scenario: Instantiating it
- **WHEN** a program runs `Lzma()`
- **THEN** a `TypeError` is raised reading `Lzma has no instances — send its functions to the class, as in Lzma.compress(b"data")`

### Requirement: Data is compressed as lzma compresses it
`Lzma`'s functions and its two streaming classes SHALL answer what `lzma`
answers, as POOP values; `open` SHALL answer a `File`; a filter chain SHALL be
a `list` of `dict`s.

#### Scenario: A round trip
- **WHEN** a program runs `Lzma.decompress(Lzma.compress(b"hello")).print()`
- **THEN** it prints `b'hello'`

#### Scenario: A raw stream with a filter chain
- **WHEN** a program runs `f = [{"id": Lzma.FILTER_LZMA2, "preset": 6}]` and `Lzma.decompress(Lzma.compress(b"raw", Lzma.FORMAT_RAW, filters=f), Lzma.FORMAT_RAW, filters=f).print()`
- **THEN** it prints `b'raw'`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message, and a stream `lzma` cannot read SHALL raise `Lzma.LZMAError` with
`lzma`'s sentence.

#### Scenario: A filter that is not a dict
- **WHEN** a program runs `Lzma.compress(b"x", filters=[5])`
- **THEN** a `TypeError` is raised reading `#compress's filters must hold dicts, got an int`
