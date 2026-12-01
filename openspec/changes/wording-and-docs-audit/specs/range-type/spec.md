# Spec Delta

## ADDED Requirements

### Requirement: A range answers its length and its truth whatever its size
`len()` SHALL answer the number of elements of a range as an `int`, and the
truth of a range SHALL be whether it has any, for a range of any size,
including one with more elements than CPython's own length can count.

#### Scenario: The length of a huge range
- **WHEN** a program runs `range(10**30).len().print()`
- **THEN** the output is `1000000000000000000000000000000`

#### Scenario: A step
- **WHEN** a program runs `range(0, 10**30, 7).len().print()`
- **THEN** the output is `142857142857142857142857142858`

#### Scenario: A descending range
- **WHEN** a program runs `range(10**30, 0, -1).len().print()`
- **THEN** the output is `1000000000000000000000000000000`

#### Scenario: The truth of a huge range
- **WHEN** a program runs `bool(range(10**30)).print()` and then `range(10**30).not_().print()`
- **THEN** the output is `True`, then `False`

#### Scenario: An index past the end of a huge range
- **WHEN** a program runs `range(10**30).at(10**31)`
- **THEN** an `IndexError` is raised reading `range has no element at 10000000000000000000000000000000 — it has 1000000000000000000000000000000 elements`
