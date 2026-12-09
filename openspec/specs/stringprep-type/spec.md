# stringprep-type Specification

## Purpose

Stringprep, the injected class mirroring Python's stringprep module, which holds the tables of RFC 3454.

## Requirements

### Requirement: Stringprep is reachable and has no instances
`Stringprep` SHALL be in scope in every program with no import, SHALL answer
`Stringprep` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Stringprep.name().print()`
- **THEN** it prints `Stringprep`

#### Scenario: Instantiating it
- **WHEN** a program runs `Stringprep()`
- **THEN** a `TypeError` is raised reading `Stringprep has no instances — send its functions to the class, as in Stringprep.in_table_c11(" ")`

### Requirement: The tables answer as stringprep's do
Each `in_table_*` message SHALL answer what Python's function of that name
answers, as a `bool`, and `map_table_b2` and `map_table_b3` SHALL answer it as
a `str`.

#### Scenario: A space
- **WHEN** a program runs `Stringprep.in_table_c11(" ").print()`
- **THEN** it prints `True`

#### Scenario: A sharp s
- **WHEN** a program runs `Stringprep.map_table_b3("ß").print()`
- **THEN** it prints `ss`

### Requirement: Refusals are POOP's
A value that is not a `str` of one character SHALL be refused as a
`TypeError` naming the message.

#### Scenario: Two characters
- **WHEN** a program runs `Stringprep.in_table_a1("ab")`
- **THEN** a `TypeError` is raised reading `#in_table_a1 expects a str of one character, got a str of length 2`
