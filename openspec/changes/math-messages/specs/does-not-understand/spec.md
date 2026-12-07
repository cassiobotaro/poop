## ADDED Requirements

### Requirement: A message that moved to Math names its Math spelling
A refusal of `isqrt`, `factorial`, `gcd`, `lcm`, `comb` or `perm` sent to an
`int` or a `bool`, or of `isnan`, `isinf`, `isfinite`, `isnormal`,
`issubnormal` or `signbit` sent to a `float`, SHALL name the `Math` function
that answers it, with the receiver as its first argument.

#### Scenario: factorial on an int
- **WHEN** a program sends `factorial()` to `(5)`
- **THEN** an `AttributeError` is raised reading `int does not understand #factorial — it is a Math function: Math.factorial(5)`

#### Scenario: gcd on an int
- **WHEN** a program sends `gcd(6)` to `(4)`
- **THEN** an `AttributeError` is raised reading `int does not understand #gcd — it is a Math function: Math.gcd(4, …)`

#### Scenario: isnan on a float
- **WHEN** a program sends `isnan()` to `(2.5)`
- **THEN** an `AttributeError` is raised reading `float does not understand #isnan — it is a Math function: Math.isnan(2.5)`
