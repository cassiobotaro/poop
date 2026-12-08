# csv-type Specification

## Purpose

The injected `Csv` class: Python's `csv` module, its constants and its functions.

## Requirements

### Requirement: Csv is an injected class with no instances
`Csv` SHALL be in scope in every program with no import, SHALL answer `Csv`
to `name`, SHALL refuse to be instantiated, and SHALL refuse to be shadowed.

#### Scenario: Instantiating Csv
- **WHEN** a program runs `Csv()`
- **THEN** a `TypeError` is raised with `Csv has no instances — send its functions to the class, as in Csv.reader(["a,b", "1,2"])`

#### Scenario: Shadowing Csv
- **WHEN** a program contains `Csv = 1`
- **THEN** validation fails

### Requirement: Csv answers every name of csv.__all__
Every name in Python 3.15's `csv.__all__` SHALL be reachable on `Csv` under
that name. The `QUOTE_*` constants SHALL be `int` attributes.

#### Scenario: A constant
- **WHEN** a program runs `Csv.QUOTE_ALL.print()`
- **THEN** it prints `1`

### Requirement: Csv's functions take csv's parameters
`reader`, `writer`, `register_dialect`, `unregister_dialect`, `get_dialect`,
`list_dialects` and `field_size_limit` SHALL be messages of `Csv` with
`csv`'s parameters, answering POOP values.

#### Scenario: A registered dialect
- **WHEN** a program runs `Csv.register_dialect("pipes", delimiter="|")` and then `Csv.get_dialect("pipes").delimiter.print()`
- **THEN** it prints `|`

#### Scenario: The dialect names
- **WHEN** a program runs `Csv.list_dialects().repr().print()`
- **THEN** it prints `['excel', 'excel-tab', 'unix']`

#### Scenario: An unknown dialect
- **WHEN** a program runs `Csv.get_dialect("nope")`
- **THEN** a `Csv.Error` is raised with `unknown dialect`
