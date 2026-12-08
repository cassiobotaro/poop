## MODIFIED Requirements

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
