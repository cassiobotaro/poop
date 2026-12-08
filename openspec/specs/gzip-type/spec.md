# gzip-type Specification

## Purpose

`Gzip`, the injected class that mirrors Python's `gzip` module: its functions
as class-side messages, the `File` that `open` answers, and what each refuses.

## Requirements

### Requirement: Gzip is injected and has no instances
`Gzip` SHALL be in scope in every program with no import, SHALL answer `Gzip`
to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Gzip is named
- **WHEN** a program runs `Gzip.name().print()`
- **THEN** it prints `Gzip`

#### Scenario: Gzip has no instances
- **WHEN** a program runs `Gzip()`
- **THEN** it fails with `TypeError: Gzip has no instances — send its functions to the class, as in Gzip.compress(b"data")`

### Requirement: Gzip compresses bytes
`Gzip.compress` and `Gzip.decompress` SHALL take bytes-like data with `gzip`'s
parameters and answer `bytes`.

#### Scenario: A round trip
- **WHEN** a program runs `Gzip.decompress(Gzip.compress(b"hello")).print()`
- **THEN** it prints `b'hello'`

### Requirement: Gzip.open answers a File
`Gzip.open` SHALL take a `str`, a `Path` or an open binary `File`, and SHALL
answer a `File` that reads and writes `bytes` in binary mode and `str` in text
mode.

#### Scenario: Text written and read back
- **WHEN** a program runs `With(lambda: Gzip.open(p, "wt")).do(lambda f: f.write("one\n"))` and then `With(lambda: Gzip.open(p, "rt")).do(lambda f: f.read().print())`
- **THEN** it prints `one`

#### Scenario: A wrong kind of file
- **WHEN** a program runs `Gzip.open(1)`
- **THEN** it fails with `TypeError: #open expects a str, a path or a file, got an int`

### Requirement: Failures keep gzip's exceptions
A stream that is not gzip SHALL raise `Gzip.BadGzipFile`, under `OSError`,
with `gzip`'s sentence.

#### Scenario: Not a gzip stream
- **WHEN** a program runs `Try(lambda: Gzip.decompress(b"hello")).except_(Gzip.BadGzipFile, lambda e: e.message().print()).run()`
- **THEN** it prints `Not a gzipped file (b'he')`
