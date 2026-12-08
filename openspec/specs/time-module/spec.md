# time-module Specification

## Purpose
`Time`'s class side as Python's `time` module, with `struct_time` and `ClockInfo` (ADR 180).

## Requirements
### Requirement: Time holds the time module
`Time` SHALL answer every function of Python's `time` module as a class-side
message under the same name and parameters, except `strptime`,
`clock_settime`, `clock_settime_ns`, `tzset` and `pthread_getcpuclockid`, and
every constant of the module as a class attribute.

#### Scenario: Reading the clock
- **WHEN** a program runs `Time.time().is_instance(float).print()`
- **THEN** it prints `True`

#### Scenario: Waiting
- **WHEN** a program runs `t = Time.perf_counter()`, `Time.sleep(0.02)` and `(Time.perf_counter() - t >= 0.02).print()`
- **THEN** it prints `True`

#### Scenario: Formatting a moment
- **WHEN** a program runs `Time.strftime("%Y-%m-%d", Time.gmtime(86400)).print()`
- **THEN** it prints `1970-01-02`

#### Scenario: A constant
- **WHEN** a program runs `Time.daylight.is_instance(int).print()`
- **THEN** it prints `True`

### Requirement: struct_time is a tuple with attribute fields
`Time.struct_time` SHALL be a `tuple` type of nine fields whose `tm_*`
fields are read-only attributes, built from one sequence of nine to eleven
fields.

#### Scenario: A field
- **WHEN** a program runs `Time.gmtime(0).tm_year.print()`
- **THEN** it prints `1970`

#### Scenario: Building one
- **WHEN** a program runs `Time.struct_time([2026, 12, 8, 9, 30, 0, 1, 342, 0]).tm_hour.print()`
- **THEN** it prints `9`

#### Scenario: Too few fields
- **WHEN** a program runs `Time.struct_time([1, 2])`
- **THEN** a `TypeError` is raised reading `struct_time expects nine to eleven fields, got 2`

### Requirement: A clock's facts are attributes
`Time.get_clock_info(name)` SHALL answer a `ClockInfo` whose
`implementation`, `monotonic`, `adjustable` and `resolution` are attributes.

#### Scenario: A monotonic clock
- **WHEN** a program runs `Time.get_clock_info("monotonic").monotonic.print()`
- **THEN** it prints `True`

### Requirement: A shared name answers by receiver
`strftime` and `tzname` SHALL answer the `time` module's on `Time` and
`datetime.time`'s on a `Time` value. `strptime` SHALL stay `datetime.time`'s.

#### Scenario: strftime on a value
- **WHEN** a program runs `Time(9, 30).strftime("%H:%M").print()`
- **THEN** it prints `09:30`

#### Scenario: tzname on the class
- **WHEN** a program runs `Time.tzname.len().print()`
- **THEN** it prints `2`

### Requirement: A wrong argument is refused in POOP's words
A wrong kind SHALL be refused in POOP's words, and a wrong value SHALL raise
`time`'s own sentence as its mirror.

#### Scenario: A wrong kind
- **WHEN** a program runs `Time.sleep("1")`
- **THEN** a `TypeError` is raised reading `#sleep expects a number of seconds, got a str`

#### Scenario: A wrong value
- **WHEN** a program runs `Time.sleep(-1)`
- **THEN** a `ValueError` is raised reading `sleep length must be non-negative`
