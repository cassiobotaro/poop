# tomllib-type Specification

## Purpose

`Tomllib`, the injected class that mirrors Python's `tomllib` module: its
functions as class-side messages, the POOP values a document answers as, and
what each refuses.

## Requirements

### Requirement: Tomllib is injected and has no instances
`Tomllib` SHALL be in scope in every program with no import, SHALL answer
`Tomllib` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Tomllib is named
- **WHEN** a program runs `Tomllib.name().print()`
- **THEN** it prints `Tomllib`

#### Scenario: Tomllib has no instances
- **WHEN** a program runs `Tomllib()`
- **THEN** it fails with `TypeError: Tomllib has no instances — send its functions to the class, as in Tomllib.loads('a = 1')`

### Requirement: Tomllib parses TOML into POOP values
`Tomllib.loads` SHALL take a `str` and `Tomllib.load` a `File` opened in binary
mode, and both SHALL answer a `dict` whose values are POOP values, dates and
times as `Date`, `Time` and `DateTime`.

#### Scenario: A document with a date
- **WHEN** a program runs `Tomllib.loads("born = 1815-12-10").at("born").class_name().print()`
- **THEN** it prints `Date`

#### Scenario: parse_float receives the text
- **WHEN** a program runs `Tomllib.loads("x = 0.1", parse_float=lambda t: Decimal(t)).repr().print()`
- **THEN** it prints `{'x': Decimal('0.1')}`

#### Scenario: A text file is refused
- **WHEN** a program runs `Tomllib.load(Path("a.toml").open())`
- **THEN** it fails with `TypeError: #load expects a file opened in binary mode, as in Path("config.toml").open("rb"), got a text file`

### Requirement: A bad document raises TOMLDecodeError
A document that is not TOML SHALL raise `Tomllib.TOMLDecodeError`, under
`ValueError`, with `tomllib`'s sentence.

#### Scenario: A key with no value
- **WHEN** a program runs `Try(lambda: Tomllib.loads("a b")).except_(Tomllib.TOMLDecodeError, lambda e: e.message().print()).run()`
- **THEN** it prints `Expected '=' after a key in a key/value pair (at line 1, column 3)`
