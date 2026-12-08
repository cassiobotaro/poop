# cmath-type Specification

## Purpose

`Cmath`, the injected class that mirrors Python's `cmath` module: what it answers and what it refuses.

## Requirements

### Requirement: Cmath is reachable and has no instances
`Cmath` SHALL be in scope in every program with no import, SHALL answer
`Cmath` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Cmath.name().print()`
- **THEN** it prints `Cmath`

#### Scenario: Instantiating it
- **WHEN** a program runs `Cmath()`
- **THEN** a `TypeError` is raised reading `Cmath has no instances — send its functions to the class, as in Cmath.sqrt(-1)`

### Requirement: Every cmath name is mirrored
Every public name of Python 3.15's `cmath` SHALL be an attribute or a message
of `Cmath`, answering what `cmath` answers as a POOP value.

#### Scenario: The root of a negative number
- **WHEN** a program runs `Cmath.sqrt(-4).print()`
- **THEN** it prints `2j`

#### Scenario: Polar coordinates
- **WHEN** a program runs `Cmath.polar(1j).repr().print()`
- **THEN** it prints `(1.0, 1.5707963267948966)`

#### Scenario: A complex constant
- **WHEN** a program runs `Cmath.infj.print()`
- **THEN** it prints `infj`

### Requirement: Refusals are POOP's
A value of the wrong kind SHALL be refused as a `TypeError` naming the
message, and a value outside a function's domain SHALL keep `cmath`'s
sentence as a `ValueError`.

#### Scenario: A str
- **WHEN** a program runs `Cmath.sqrt("x")`
- **THEN** a `TypeError` is raised reading `#sqrt expects a number, got a str`

#### Scenario: The logarithm of zero
- **WHEN** a program runs `Cmath.log(0)`
- **THEN** a `ValueError` is raised reading `math domain error`
