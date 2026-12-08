# normal-dist-type Specification

## Purpose

`Statistics.NormalDist`, Python's `statistics.NormalDist` as a POOP class.

## Requirements

### Requirement: NormalDist is built from mu and sigma or from samples
`Statistics.NormalDist(mu, sigma)` SHALL build a distribution, defaulting to
`mu=0.0` and `sigma=1.0`, and `Statistics.NormalDist.from_samples(data)` SHALL
build one from data. It SHALL print as Python prints it.

#### Scenario: Built from parameters
- **WHEN** a program runs `Statistics.NormalDist(100, 15).print()`
- **THEN** it prints `NormalDist(mu=100.0, sigma=15.0)`

#### Scenario: Built from samples
- **WHEN** a program runs `Statistics.NormalDist.from_samples([1, 2, 3]).print()`
- **THEN** it prints `NormalDist(mu=2.0, sigma=1.0)`

#### Scenario: A negative sigma
- **WHEN** a program runs `Statistics.NormalDist(0, -1)`
- **THEN** a `StatisticsError` is raised reading `sigma must be non-negative`

### Requirement: NormalDist's properties and methods are messages
`mean`, `median`, `mode`, `stdev` and `variance` SHALL be read-only attributes
answering a `float`, as Python's properties are, and `pdf`, `cdf`, `inv_cdf`,
`zscore`, `overlap`, `quantiles` and `samples` SHALL be messages answering
what Python's methods answer.

#### Scenario: A property
- **WHEN** a program runs `Statistics.NormalDist(1, 2).variance.print()`
- **THEN** it prints `4.0`

#### Scenario: A cumulative probability
- **WHEN** a program runs `Statistics.NormalDist(100, 15).cdf(115).print()`
- **THEN** it prints `0.8413447460685429`

#### Scenario: A wrong kind
- **WHEN** a program runs `Statistics.NormalDist().overlap(1)`
- **THEN** a `TypeError` is raised reading `#overlap expects a NormalDist, got an int`

### Requirement: NormalDist answers Python's arithmetic
A `NormalDist` SHALL answer `+` and `-` with a number or another `NormalDist`,
`*` and `/` with a number, `==`, and `negated()`, as Python's does.

#### Scenario: Scaled and shifted
- **WHEN** a program runs `(Statistics.NormalDist(1, 2) * 2 + 1).print()`
- **THEN** it prints `NormalDist(mu=3.0, sigma=4.0)`

#### Scenario: Two distributions added
- **WHEN** a program runs `(Statistics.NormalDist(1, 3) + Statistics.NormalDist(1, 4)).print()`
- **THEN** it prints `NormalDist(mu=2.0, sigma=5.0)`
