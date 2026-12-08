# unicodedata-type Specification

## Purpose

`Unicodedata`, the injected class that mirrors Python's `unicodedata`
module: its functions as class-side messages, its database objects and the
grapheme segments it answers.

## Requirements

### Requirement: Unicodedata is reachable and has no instances
`Unicodedata` SHALL be in scope in every program with no import, SHALL answer
`Unicodedata` to `name()` sent with no argument, and SHALL refuse to be
instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Unicodedata.name().print()`
- **THEN** it prints `Unicodedata`

#### Scenario: Instantiating it
- **WHEN** a program runs `Unicodedata()`
- **THEN** a `TypeError` is raised reading `Unicodedata has no instances — send its functions to the class, as in Unicodedata.name("é")`

#### Scenario: Shadowing it
- **WHEN** a program contains `Unicodedata = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every unicodedata function is a message of Unicodedata
`Unicodedata` SHALL answer every public function of Python 3.15's
`unicodedata` as a message under the same name and parameters, answering what
`unicodedata` answers as a POOP value.

#### Scenario: A character's name
- **WHEN** a program runs `Unicodedata.name("é").print()`
- **THEN** it prints `LATIN SMALL LETTER E WITH ACUTE`

#### Scenario: A name with a default
- **WHEN** a program runs `Unicodedata.name("\x00", None).print()`
- **THEN** it prints `None`

#### Scenario: Normalizing
- **WHEN** a program runs `Unicodedata.normalize("NFD", "é").len().print()`
- **THEN** it prints `2`

#### Scenario: A character's category
- **WHEN** a program runs `Unicodedata.category("A").print()`
- **THEN** it prints `Lu`

### Requirement: The database version and UCD are attributes
`Unicodedata` SHALL hold `unidata_version`, `UCD` and `ucd_3_2_0` as
attributes; `ucd_3_2_0` SHALL answer the database functions for Unicode 3.2.0
and hold `unidata_version` as an attribute.

#### Scenario: The old database
- **WHEN** a program runs `Unicodedata.ucd_3_2_0.unidata_version.print()`
- **THEN** it prints `3.2.0`

### Requirement: iter_graphemes answers segments
`iter_graphemes` SHALL answer a one-shot iterator of segments whose `start`
and `end` are attributes and which print as their cluster.

#### Scenario: A segment's bounds
- **WHEN** a program runs `g = Unicodedata.iter_graphemes("éx").next()` and `(g.start, g.end).print()`
- **THEN** it prints `0 2`

### Requirement: A wrong argument is refused
A wrong kind SHALL be refused as a `TypeError` in POOP's words; a wrong value
SHALL raise `unicodedata`'s own exception and sentence.

#### Scenario: Two characters
- **WHEN** a program runs `Unicodedata.category("ab")`
- **THEN** a `TypeError` is raised reading `#category expects a str of one character, got a str of length 2`

#### Scenario: An unknown name
- **WHEN** a program runs `Unicodedata.lookup("NOPE")`
- **THEN** a `KeyError` is raised reading `undefined character name 'NOPE'`
