## MODIFIED Requirements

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
