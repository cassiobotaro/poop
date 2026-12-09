# zoneinfo-type Specification

## Purpose

`ZoneInfo`, the injected type that mirrors Python's `zoneinfo` module: how a
program builds a zone, the messages it answers, the module names it holds and
its refusals.

## Requirements

### Requirement: ZoneInfo is reachable under its own name
`ZoneInfo` SHALL be in scope in every program with no import, SHALL answer
`ZoneInfo` to `name()`, and SHALL NOT be rebindable.

#### Scenario: Its name
- **WHEN** a program runs `ZoneInfo.name().print()`
- **THEN** it prints `ZoneInfo`

#### Scenario: Shadowing it
- **WHEN** a program contains `ZoneInfo = 1`
- **THEN** validation fails as it does for `Try = 1`

### Requirement: Calling ZoneInfo builds a zone from the tz database
`ZoneInfo(key)` SHALL answer the zone Python's `ZoneInfo(key)` answers, the
same zone for the same key. `no_cache(key)` and `from_file(file_obj, key=None)`
SHALL be class-side; `from_file` SHALL take a `File` opened in binary mode.

#### Scenario: A key
- **WHEN** a program runs `ZoneInfo("America/Sao_Paulo").print()`
- **THEN** it prints `America/Sao_Paulo`

#### Scenario: The cache
- **WHEN** a program runs `(ZoneInfo("UTC") == ZoneInfo("UTC")).print()`
- **THEN** it prints `True`

#### Scenario: A file
- **WHEN** a program runs `ZoneInfo.from_file(Path("/usr/share/zoneinfo/UTC").open("rb"), key="U").print()`
- **THEN** it prints `U`

### Requirement: Python's attributes are attributes, its methods messages
`key` SHALL be a read-only attribute. `utcoffset`, `dst`, `tzname`,
`fromutc` and `clear_cache` SHALL be messages answering what Python's answer.

#### Scenario: The key
- **WHEN** a program runs `ZoneInfo("Asia/Tokyo").key.print()`
- **THEN** it prints `Asia/Tokyo`

#### Scenario: An offset at a moment
- **WHEN** a program runs `ZoneInfo("America/Sao_Paulo").utcoffset(DateTime(2018, 7, 15)).print()`
- **THEN** it prints `-1 day, 21:00:00`

### Requirement: The module's names are class-side
`available_timezones()` and `reset_tzpath(to=None)` SHALL be class-side
messages, `TZPATH` a class attribute that `reset_tzpath` rebinds, and
`ZoneInfoNotFoundError` a class attribute that is a `KeyError`.

#### Scenario: The available zones
- **WHEN** a program runs `ZoneInfo.available_timezones().includes("Europe/Lisbon").print()`
- **THEN** it prints `True`

#### Scenario: A missing key
- **WHEN** a program runs `ZoneInfo("Nope/Zone")`
- **THEN** a `ZoneInfoNotFoundError` is raised reading `No time zone found with key Nope/Zone`, and `except_(KeyError, …)` catches it

### Requirement: Values read back as POOP spells them
`repr` SHALL answer Python's with `zoneinfo.` dropped.

#### Scenario: A zone's repr
- **WHEN** a program runs `ZoneInfo("UTC").repr().print()`
- **THEN** it prints `ZoneInfo(key='UTC')`

### Requirement: Refusals
A wrong kind SHALL be refused in POOP's words; a wrong value SHALL raise
`zoneinfo`'s sentence as the mirror.

#### Scenario: A key that is not a str
- **WHEN** a program runs `ZoneInfo(5)`
- **THEN** a `TypeError` is raised reading `ZoneInfo's key must be a str, got an int`

#### Scenario: A text file
- **WHEN** a program runs `ZoneInfo.from_file(Path("a.txt").open())`
- **THEN** a `TypeError` is raised reading `#from_file's file_obj must be a file opened as bytes, as in Path("UTC").open("rb"), got a file opened as text`

### Requirement: InvalidTZPathWarning is a RuntimeWarning on ZoneInfo
`ZoneInfo.InvalidTZPathWarning` SHALL be the mirror of
`zoneinfo.InvalidTZPathWarning`, under `RuntimeWarning`, which `Warnings`
filters and records.

#### Scenario: Its parent
- **WHEN** a program runs `ZoneInfo.InvalidTZPathWarning.superclass().print()`
- **THEN** it prints `RuntimeWarning`
