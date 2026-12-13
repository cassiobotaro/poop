# statistics-type Specification

## Purpose

`Statistics`, the injected class that mirrors Python's `statistics` module:
its functions as class-side messages, its two classes as attributes, what each
answers and what each refuses.

## Requirements

### Requirement: Statistics is reachable and has no instances
`Statistics` SHALL be in scope in every program with no import, SHALL answer
`Statistics` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Statistics.name().print()`
- **THEN** it prints `Statistics`

#### Scenario: Instantiating it
- **WHEN** a program runs `Statistics()`
- **THEN** a `TypeError` is raised reading `Statistics has no instances — send its functions to the class, as in Statistics.mean([1, 2, 3])`

#### Scenario: Shadowing it
- **WHEN** a program contains `Statistics = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every statistics name is reachable on Statistics
`Statistics` SHALL answer every name in Python 3.15's `statistics.__all__`:
each function as a message under the same name and parameters, answering the
value `statistics` answers as a POOP value, and `NormalDist` and
`StatisticsError` as attributes.

#### Scenario: A mean of ints
- **WHEN** a program runs `Statistics.mean([1, 2, 3]).class_name().print()`
- **THEN** it prints `int`

#### Scenario: A median of an even count
- **WHEN** a program runs `Statistics.median([1, 3]).print()`
- **THEN** it prints `2.0`

#### Scenario: A mode of any elements
- **WHEN** a program runs `Statistics.mode(["red", "blue", "red"]).print()`
- **THEN** it prints `red`

#### Scenario: Quantiles with keyword-only options
- **WHEN** a program runs `Statistics.quantiles([1, 2, 3, 4], n=2).repr().print()`
- **THEN** it prints `[2.5]`

#### Scenario: A standard deviation
- **WHEN** a program runs `Statistics.pstdev([2, 4, 4, 4, 5, 5, 7, 9]).print()`
- **THEN** it prints `2.0`

### Requirement: linear_regression answers a named pair
`Statistics.linear_regression` SHALL answer a `LinearRegression`, a `tuple`
of two `float`s that answers the attributes `slope` and `intercept` and prints as Python
prints it.

#### Scenario: Its fields
- **WHEN** a program runs `Statistics.linear_regression([1, 2, 3], [3, 5, 7]).slope.print()`
- **THEN** it prints `2.0`

#### Scenario: Taken apart
- **WHEN** a program runs `slope, intercept = Statistics.linear_regression([1, 2, 3], [3, 5, 7])` then `intercept.print()`
- **THEN** it prints `1.0`

#### Scenario: Its repr
- **WHEN** a program runs `Statistics.linear_regression([1, 2, 3], [3, 5, 7]).repr().print()`
- **THEN** it prints `LinearRegression(slope=2.0, intercept=1.0)`

### Requirement: kde and kde_random answer blocks
`Statistics.kde` SHALL answer a block of one argument and
`Statistics.kde_random` a block of none, each answering a `float`.

#### Scenario: A density
- **WHEN** a program runs `Statistics.kde([1, 2, 3], h=1)(2).print()`
- **THEN** it prints `0.2942945764799065`

#### Scenario: A seeded sample
- **WHEN** a program runs `Statistics.kde_random([1, 2, 3], h=1, seed=7)().class_name().print()`
- **THEN** it prints `float`

### Requirement: A Decimal and a Fraction are real numbers
Where `Statistics` takes a real number it SHALL take a `Decimal` and a `Fraction`,
and SHALL answer the kind Python's function answers.

#### Scenario: A decimal or a fraction
- **WHEN** a program runs `Statistics.mean([Decimal("1.5"), Decimal("2.5")]).print()`
- **THEN** it prints `2`, a `Decimal`

### Requirement: A wrong kind is refused in POOP's words
A wrong kind of argument SHALL raise a `TypeError` that names the message and
what it expects.

#### Scenario: A str among numbers
- **WHEN** a program runs `Statistics.mean([1, "2"])`
- **THEN** a `TypeError` is raised reading `#mean expects a real number, got a str`

#### Scenario: Elements that do not order
- **WHEN** a program runs `Statistics.median_low([1, "a"])`
- **THEN** a `TypeError` is raised reading `#median_low expects elements that can be ordered among themselves`

### Requirement: A wrong value raises StatisticsError
A value `statistics` refuses SHALL raise `Statistics.StatisticsError` with
`statistics`'s own sentence, and `StatisticsError` SHALL be caught by
`except_(ValueError, …)`.

#### Scenario: No data
- **WHEN** a program runs `Statistics.mean([])`
- **THEN** a `StatisticsError` is raised reading `mean requires at least one data point`

#### Scenario: Caught as a ValueError
- **WHEN** a program runs `Try(lambda: Statistics.mean([])).except_(ValueError, lambda e: e.kind().name().print()).run()`
- **THEN** it prints `StatisticsError`
