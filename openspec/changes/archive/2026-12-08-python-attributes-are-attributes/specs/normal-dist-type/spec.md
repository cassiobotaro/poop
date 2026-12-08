## MODIFIED Requirements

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
