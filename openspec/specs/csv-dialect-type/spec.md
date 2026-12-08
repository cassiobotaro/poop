# csv-dialect-type Specification

## Purpose

`Csv.Dialect`, the named dialects `excel`, `excel_tab` and `unix_dialect`, and `Csv.Sniffer`.

## Requirements

### Requirement: A dialect is made with its settings as keywords
`Csv.Dialect`, `Csv.excel`, `Csv.excel_tab` and `Csv.unix_dialect` SHALL
take a dialect's eight settings as keywords. The three named dialects SHALL
carry Python's defaults; `Csv.Dialect` SHALL carry none. A dialect SHALL print
as its class name with the settings that differ from its class's defaults.

#### Scenario: Overriding a named dialect
- **WHEN** a program runs `Csv.excel(delimiter=";").print()`
- **THEN** it prints `excel(delimiter=';')`

#### Scenario: An invalid setting
- **WHEN** a program runs `Csv.excel(delimiter=",,")`
- **THEN** a `Csv.Error` is raised with `"delimiter" must be a unicode character, not a string of length 2`

#### Scenario: An unknown setting
- **WHEN** a program runs `Csv.excel(width=3)`
- **THEN** a `TypeError` is raised with `#excel has no setting named width`

### Requirement: A dialect's settings are read-only attributes
Each of the eight settings SHALL be an attribute answering its value, and
SHALL NOT be assignable.

#### Scenario: Reading a setting
- **WHEN** a program runs `Csv.excel_tab().delimiter.repr().print()`
- **THEN** it prints `'\t'`

#### Scenario: Assigning a setting
- **WHEN** a program runs `Csv.excel().delimiter = ";"`
- **THEN** an `AttributeError` is raised

### Requirement: Sniffer guesses a dialect
`Csv.Sniffer()` SHALL answer `sniff` with a dialect, `has_header` with a
`bool`, and SHALL hold `preferred` as an assignable attribute.

#### Scenario: Sniffing a delimiter
- **WHEN** a program runs `Csv.Sniffer().sniff("a;b\n1;2\n").delimiter.print()`
- **THEN** it prints `;`

#### Scenario: A header
- **WHEN** a program runs `Csv.Sniffer().has_header("name,age\nAna,3\n").print()`
- **THEN** it prints `True`
