## ADDED Requirements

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
