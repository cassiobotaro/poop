# string-type Specification

## Purpose

`String`, the injected class that mirrors Python's `string` module: its
constants as attributes, `capwords` as a class-side message, and its two
classes as attributes.

## Requirements

### Requirement: String is reachable and has no instances
`String` SHALL be in scope in every program with no import, SHALL answer
`String` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `String.name().print()`
- **THEN** it prints `String`

#### Scenario: Instantiating it
- **WHEN** a program runs `String()`
- **THEN** a `TypeError` is raised reading `String has no instances — send its functions to the class, as in String.capwords("hello world")`

#### Scenario: Shadowing it
- **WHEN** a program contains `String = 1`
- **THEN** validation fails as it does for `Math = 1`

#### Scenario: It is not the type of a string
- **WHEN** a program runs `"a".class_name().print()`
- **THEN** it prints `str`

### Requirement: Every string name is reachable on String
`String` SHALL answer every name in Python 3.15's `string.__all__`: each
constant as an attribute holding Python's `str`, `capwords` as a message, and
`Formatter` and `Template` as attributes.

#### Scenario: A constant
- **WHEN** a program runs `String.digits.print()`
- **THEN** it prints `0123456789`

#### Scenario: A constant is a str
- **WHEN** a program runs `String.punctuation.class_name().print()`
- **THEN** it prints `str`

#### Scenario: capwords
- **WHEN** a program runs `String.capwords("hello   wORLD").print()`
- **THEN** it prints `Hello World`

#### Scenario: capwords with a separator
- **WHEN** a program runs `String.capwords("a-b-c", "-").print()`
- **THEN** it prints `A-B-C`

### Requirement: capwords refuses in POOP's words
`String.capwords` SHALL refuse a non-`str` argument and an empty separator
with POOP's sentences.

#### Scenario: A wrong kind
- **WHEN** a program runs `String.capwords(1)`
- **THEN** a `TypeError` is raised reading `#capwords expects a str, got an int`

#### Scenario: An empty separator
- **WHEN** a program runs `String.capwords("a", "")`
- **THEN** a `ValueError` is raised reading `#capwords expects a non-empty separator`
