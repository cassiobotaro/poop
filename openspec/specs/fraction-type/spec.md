# fraction-type Specification

## Purpose

`Fraction`, the injected class that is Python's `fractions.Fraction`: how a
value is built, what it answers and how it mixes with the other numbers.

## Requirements

### Requirement: Fraction is reachable and builds values
`Fraction` SHALL be in scope in every program with no import, SHALL answer
`Fraction` to `name()`, and SHALL build a value as Python's constructor does.

#### Scenario: From two ints
- **WHEN** a program runs `Fraction(6, 8).print()`
- **THEN** it prints `3/4`

#### Scenario: Invalid text
- **WHEN** a program runs `Fraction("abc")`
- **THEN** a `ValueError` is raised reading `'abc' is not a valid Fraction`

#### Scenario: A zero denominator
- **WHEN** a program runs `Fraction(1, 0)`
- **THEN** a `ZeroDivisionError` is raised reading `a Fraction's denominator cannot be zero`

### Requirement: Operators follow CPython's numeric tower
A `Fraction` SHALL answer a `Fraction` with an `int` or a `bool`, a `float`
with a `float` and a `complex` with a `complex`, on either side; a `Decimal`
operand SHALL raise a `TypeError`. Comparison SHALL be exact across the real
numbers.

#### Scenario: With an int
- **WHEN** a program runs `(1 + Fraction(3, 4)).print()`
- **THEN** it prints `7/4`

#### Scenario: With a float
- **WHEN** a program runs `(Fraction(3, 4) + 0.5).print()`
- **THEN** it prints `1.25`

#### Scenario: Equal to a float
- **WHEN** a program runs `(0.75 == Fraction(3, 4)).print()`
- **THEN** it prints `True`

### Requirement: A value answers Python's Fraction methods
A value SHALL answer `limit_denominator`, `is_integer`, `as_integer_ratio` and
`conjugate`, its properties `numerator`, `denominator`, `real` and `imag` as
read-only attributes, and `abs`, `round`, `divmod`, `pow`, `floor`, `ceil`, `trunc` and
`negated`.

#### Scenario: limit_denominator
- **WHEN** a program runs `Fraction(355, 113).limit_denominator(10).print()`
- **THEN** it prints `22/7`

#### Scenario: numerator
- **WHEN** a program runs `Fraction(3, 4).numerator.print()`
- **THEN** it prints `3`
