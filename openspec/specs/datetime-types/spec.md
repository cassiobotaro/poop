# datetime-types Specification

## Purpose

`Date`, `Time`, `DateTime`, `TimeDelta` and `TimeZone`, the injected types
that mirror Python's `datetime` module: how a program builds each, the
messages each answers, its constants, its operators and its refusals.

## Requirements

### Requirement: The five types are reachable under their own names
`Date`, `Time`, `DateTime`, `TimeDelta` and `TimeZone` SHALL be in scope in
every program with no import, SHALL answer their own names to `name()`, and
SHALL NOT be rebindable.

#### Scenario: A name
- **WHEN** a program runs `DateTime.name().print()`
- **THEN** it prints `DateTime`

#### Scenario: Shadowing one
- **WHEN** a program contains `Date = 1`
- **THEN** validation fails as it does for `Try = 1`

### Requirement: Calling a type builds a value
Each type SHALL build a value from the arguments its Python twin takes, with
the same names and defaults.

#### Scenario: A date
- **WHEN** a program runs `Date(2026, 12, 7).print()`
- **THEN** it prints `2026-12-07`

#### Scenario: A duration from keywords
- **WHEN** a program runs `TimeDelta(days=1, hours=2).print()`
- **THEN** it prints `1 day, 2:00:00`

#### Scenario: A zone with a name
- **WHEN** a program runs `TimeZone(TimeDelta(hours=-3), "BRT").print()`
- **THEN** it prints `BRT`

### Requirement: Every Python method is a message
Each type SHALL answer every public method of its Python twin under the same
name and parameters, as a POOP value, except `utcnow` and
`utcfromtimestamp`. Python's class methods SHALL be class-side messages.
`timetuple` and `utctimetuple` SHALL answer a `Time.struct_time` (ADR 180).

#### Scenario: A weekday
- **WHEN** a program runs `Date(2026, 12, 7).weekday().print()`
- **THEN** it prints `0`

#### Scenario: A class-side constructor
- **WHEN** a program runs `Date.fromisoformat("2026-12-07").print()`
- **THEN** it prints `2026-12-07`

#### Scenario: Combining a date and a time
- **WHEN** a program runs `DateTime.combine(Date(2026, 12, 7), Time(9, 30)).print()`
- **THEN** it prints `2026-12-07 09:30:00`

#### Scenario: A day of the year
- **WHEN** a program runs `DateTime(2026, 12, 8, 9, 30).timetuple().tm_yday.print()`
- **THEN** it prints `342`

### Requirement: A field and a constant are attributes
A value's fields SHALL be read-only attributes, as Python's are, and the class constants `min`, `max`,
`resolution` and `TimeZone.utc` SHALL be attributes.

#### Scenario: A field
- **WHEN** a program runs `Date(2026, 12, 7).year.print()`
- **THEN** it prints `2026`

#### Scenario: A constant
- **WHEN** a program runs `Date.min.year.print()`
- **THEN** it prints `1`

### Requirement: Operators follow Python
Adding, subtracting, multiplying, dividing and comparing SHALL answer what
Python's `datetime` answers, and an operation Python refuses SHALL be refused
with POOP's binary refusal.

#### Scenario: A date plus a duration
- **WHEN** a program runs `(Date(2026, 12, 7) + TimeDelta(days=30)).print()`
- **THEN** it prints `2027-01-06`

#### Scenario: A date minus a date
- **WHEN** a program runs `(Date(2027, 1, 1) - Date(2026, 12, 7)).print()`
- **THEN** it prints `25 days, 0:00:00`

#### Scenario: A date plus a number
- **WHEN** a program runs `Date(2026, 1, 1) + 1`
- **THEN** a `TypeError` is raised reading `Date does not understand #+ with an int`

#### Scenario: Naive against aware
- **WHEN** a program runs `DateTime.now() - DateTime.now(TimeZone.utc)`
- **THEN** a `TypeError` is raised reading `can't subtract offset-naive and offset-aware datetimes`

### Requirement: A value reads back as POOP spells it
`repr` SHALL answer Python's text with `datetime`'s names replaced by the
injected ones.

#### Scenario: A date's repr
- **WHEN** a program runs `Date(2026, 12, 7).repr().print()`
- **THEN** it prints `Date(2026, 12, 7)`

#### Scenario: UTC's repr
- **WHEN** a program runs `TimeZone.utc.repr().print()`
- **THEN** it prints `TimeZone.utc`

### Requirement: Refusals name POOP's words
A wrong kind of argument SHALL be refused in POOP's words, and a wrong value
SHALL raise the mirror of `datetime`'s exception with its sentence.

#### Scenario: A wrong kind
- **WHEN** a program runs `Date("2026", 1, 1)`
- **THEN** a `TypeError` is raised reading `Date's year must be an int, got a str`

#### Scenario: A wrong value
- **WHEN** a program runs `Date(2026, 13, 1)`
- **THEN** a `ValueError` is raised reading `month must be in 1..12, not 13`

#### Scenario: An offset out of bounds
- **WHEN** a program runs `TimeZone(TimeDelta(hours=30))`
- **THEN** a `ValueError` is raised reading `TimeZone's offset must be strictly between -TimeDelta(hours=24) and TimeDelta(hours=24), got TimeDelta(days=1, seconds=21600)`

### Requirement: A ZoneInfo is a tzinfo
Every parameter of `Time` and `DateTime` that takes a `TimeZone` as its
`tzinfo` SHALL also take a `ZoneInfo`, and `tzinfo` SHALL answer the zone it
was given. A wrong kind SHALL be refused naming both zone types.

#### Scenario: Daylight saving time
- **WHEN** a program runs `DateTime(2018, 1, 15, 12, tzinfo=ZoneInfo("America/Sao_Paulo")).tzname().print()`
- **THEN** it prints `-02`

#### Scenario: Converting into a named zone
- **WHEN** a program runs `DateTime(2026, 1, 15, 12, tzinfo=TimeZone.utc).astimezone(ZoneInfo("Asia/Tokyo")).print()`
- **THEN** it prints `2026-01-15 21:00:00+09:00`

#### Scenario: A wrong zone
- **WHEN** a program runs `Time(9, tzinfo=5)`
- **THEN** a `TypeError` is raised reading `Time's tzinfo must be a TimeZone, a ZoneInfo or none, got an int`
