## MODIFIED Requirements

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
