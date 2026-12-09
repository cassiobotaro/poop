## MODIFIED Requirements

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
- **THEN** it fails with `TypeError: #load expects a file opened as bytes, as in Path("config.toml").open("rb"), got a text file`
