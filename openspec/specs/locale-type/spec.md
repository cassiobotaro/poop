# locale-type Specification

## Purpose

`Locale`, the injected class that mirrors Python's `locale` module: what it answers and what it refuses.

## Requirements

### Requirement: Locale is reachable and has no instances
`Locale` SHALL be in scope in every program with no import, SHALL answer
`Locale` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Locale.name().print()`
- **THEN** it prints `Locale`

#### Scenario: Instantiating it
- **WHEN** a program runs `Locale()`
- **THEN** a `TypeError` is raised reading `Locale has no instances — send its functions to the class, as in Locale.setlocale(Locale.LC_ALL, "")`

### Requirement: Numbers and text follow the locale
`Locale`'s messages SHALL answer what Python's `locale` answers for the
process's locale.

#### Scenario: Reading a float
- **WHEN** a program runs `Locale.setlocale(Locale.LC_ALL, "C")` and `Locale.atof("3.25").print()`
- **THEN** it prints `3.25`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message, and `locale`'s own failures SHALL keep their sentences.

#### Scenario: An unknown locale
- **WHEN** a program runs `Locale.setlocale(Locale.LC_ALL, "xx_XX.nope")`
- **THEN** a `Locale.Error` is raised reading `unsupported locale setting`
