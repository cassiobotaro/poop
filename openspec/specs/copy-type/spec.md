# copy-type Specification

## Purpose

`Copy`, the injected class that mirrors Python's `copy` module: what it answers and what it refuses.

## Requirements

### Requirement: Copy is reachable and has no instances
`Copy` SHALL be in scope in every program with no import, SHALL answer `Copy`
to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Copy.name().print()`
- **THEN** it prints `Copy`

#### Scenario: Instantiating it
- **WHEN** a program runs `Copy()`
- **THEN** a `TypeError` is raised reading `Copy has no instances — send its functions to the class, as in Copy.deepcopy(xs)`

### Requirement: Copies are Python's
`Copy.copy`, `Copy.deepcopy` and `Copy.replace` SHALL answer what `copy`'s
functions answer for the same values.

#### Scenario: A deep copy is independent
- **WHEN** a program runs `xs = [[1]]`, `ys = Copy.deepcopy(xs)`, `ys.at(0).append(2)` and `xs.repr().print()`
- **THEN** it prints `[[1]]`

#### Scenario: Replacing a date's field
- **WHEN** a program runs `Copy.replace(Date(2026, 1, 1), year=2027).print()`
- **THEN** it prints `2027-01-01`

### Requirement: What cannot be copied is refused in POOP's words
A value `copy` cannot rebuild SHALL be refused as a `TypeError` naming the
message and the value's class.

#### Scenario: Replacing a field of an int
- **WHEN** a program runs `Copy.replace(5, x=1)`
- **THEN** a `TypeError` is raised reading `#replace cannot copy an int`
