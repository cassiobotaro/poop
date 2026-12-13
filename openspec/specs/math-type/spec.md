# math-type Specification

## Purpose

`Math`, the injected class that mirrors Python's `math` module: its constants
as attributes, its functions as class-side messages, what each answers and what
each refuses.

## Requirements

### Requirement: Math is reachable and has no instances
`Math` SHALL be in scope in every program with no import, SHALL answer `Math`
to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Math.name().print()`
- **THEN** it prints `Math`

#### Scenario: Instantiating it
- **WHEN** a program runs `Math()`
- **THEN** a `TypeError` is raised reading `Math has no instances — send its functions to the class, as in Math.sqrt(2)`

#### Scenario: Shadowing it
- **WHEN** a program contains `Math = 1`
- **THEN** validation fails as it does for `Try = 1`

### Requirement: Math's constants are attributes
`Math.pi`, `Math.e`, `Math.tau`, `Math.inf` and `Math.nan` SHALL be the
`float`s `math` holds under the same names, read as attributes, and SHALL NOT
be reassignable.

#### Scenario: Reading pi
- **WHEN** a program runs `Math.pi.print()`
- **THEN** it prints `3.141592653589793`

#### Scenario: A constant is a float
- **WHEN** a program runs `Math.inf.class_name().print()`
- **THEN** it prints `float`

#### Scenario: Reassigning a constant
- **WHEN** a program runs `Math.pi = 3`
- **THEN** an `AttributeError` is raised reading `Math is a POOP builtin — its messages cannot be changed; only a class you defined can be`

### Requirement: Every math function is a message of Math
`Math` SHALL answer every public function of Python 3.15's `math` module,
except the `integer` namespace, under the same name and parameters, and SHALL
answer the value `math` answers, as a POOP value.

#### Scenario: A square root
- **WHEN** a program runs `Math.sqrt(2).print()`
- **THEN** it prints `1.4142135623730951`

#### Scenario: A logarithm with a base
- **WHEN** a program runs `Math.log(8, 2).print()`
- **THEN** it prints `3.0`

#### Scenario: An integer function answers an int
- **WHEN** a program runs `Math.factorial(5).class_name().print()`
- **THEN** it prints `int`

#### Scenario: A predicate answers a Boolean
- **WHEN** a program runs `Math.isnan(Math.nan).print()`
- **THEN** it prints `True`

#### Scenario: A pair answers a tuple
- **WHEN** a program runs `Math.modf(2.5).print()`
- **THEN** it prints `(0.5, 2.0)`

#### Scenario: A collection
- **WHEN** a program runs `Math.fsum([0.1, 0.2, 0.3]).print()`
- **THEN** it prints `0.6`

#### Scenario: A keyword parameter
- **WHEN** a program runs `Math.isclose(1.0, 1.05, abs_tol=0.1).print()`
- **THEN** it prints `True`

#### Scenario: floor answers what the number answers
- **WHEN** a program runs `Math.floor(2.7).print()`
- **THEN** it prints `2`, as `(2.7).floor()` does

### Requirement: A Decimal and a Fraction are real numbers
Where `Math` takes a real number it SHALL take a `Decimal` and a `Fraction`,
and SHALL answer the kind Python's function answers.

#### Scenario: A decimal or a fraction
- **WHEN** a program runs `Math.floor(Fraction(7, 2)).print()`
- **THEN** it prints `3`, and `Math.prod([Fraction(1, 2), Fraction(2, 3)]).print()` prints `1/3`

### Requirement: Math refuses a wrong kind in POOP's words
A `Math` function handed an argument of the wrong kind SHALL raise a
`TypeError` naming the message and the argument's class.

#### Scenario: A string where a number goes
- **WHEN** a program runs `Math.sqrt("2")`
- **THEN** a `TypeError` is raised reading `#sqrt expects a real number, got a str`

#### Scenario: A float where an int goes
- **WHEN** a program runs `Math.factorial(5.0)`
- **THEN** a `TypeError` is raised reading `#factorial's n must be an int, got a float`

#### Scenario: A scalar where a collection goes
- **WHEN** a program runs `Math.fsum(3)`
- **THEN** a `TypeError` is raised reading `#fsum expects a collection, got an int`

### Requirement: Math refuses a wrong value in CPython's sentence
A `Math` function handed a value outside its domain SHALL raise the mirror of
the exception `math` raises, with `math`'s sentence, unless that sentence
spells a function call.

#### Scenario: The square root of a negative
- **WHEN** a program runs `Try(lambda: Math.sqrt(-1)).except_(ValueError, lambda e: e.message().print()).run()`
- **THEN** it prints `expected a nonnegative input, got -1.0`

#### Scenario: An overflow
- **WHEN** a program runs `Math.exp(1000)`
- **THEN** an `OverflowError` is raised reading `math range error`

#### Scenario: A negative integer argument
- **WHEN** a program runs `Math.isqrt(-1)`
- **THEN** a `ValueError` is raised reading `#isqrt needs a non-negative argument, got -1`
