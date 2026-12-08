# gettext-type Specification

## Purpose

`Gettext`, the injected class that mirrors part of Python's `gettext` module: what it answers and what it refuses.

## Requirements

### Requirement: Gettext is reachable and has no instances
`Gettext` SHALL be in scope in every program with no import, SHALL answer
`Gettext` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Gettext.name().print()`
- **THEN** it prints `Gettext`

#### Scenario: Instantiating it
- **WHEN** a program runs `Gettext()`
- **THEN** a `TypeError` is raised reading `Gettext has no instances — send its functions to the class, as in Gettext.translation("app", "locale")`

### Requirement: A catalog translates as gettext does
`Gettext.translation` SHALL answer a catalog that answers Python's methods,
and a `NullTranslations` when `fallback` finds no catalog.

#### Scenario: No catalog found
- **WHEN** a program runs `Gettext.translation("app", "locale", ["fr"], True).gettext("Hello").print()` with no French catalog
- **THEN** it prints `Hello`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int as a message
- **WHEN** a program runs `Gettext.gettext(5)`
- **THEN** a `TypeError` is raised reading `#gettext's message must be a str, got an int`
