# Spec Delta

## ADDED Requirements

### Requirement: A block of N parameters receives the elements of one N-tuple
When a block is called with one positional argument and no keyword, the
argument is a `tuple` of n elements with n ≥ 2, and the block cannot take one
argument but takes exactly n, the block SHALL be called with the n elements.
A block that can take one argument SHALL receive the tuple itself.

#### Scenario: The pairs of a dict
- **WHEN** a program runs `{"a": 1, "b": 2}.items().do(lambda k, v: (k + "=" + str(v)).print())`
- **THEN** the output is `a=1` then `b=2`

#### Scenario: An index and its element
- **WHEN** a program runs `["x", "y"].enumerate().do(lambda i, s: (str(i) + s).print())`
- **THEN** the output is `0x` then `1y`

#### Scenario: Zipped values through map
- **WHEN** a program runs `list([1, 2].zip([10, 20]).map(lambda a, b: a + b)).repr().print()`
- **THEN** the output is `[11, 22]`

#### Scenario: A one-parameter block still receives the tuple
- **WHEN** a program runs `{"a": 1}.items().do(lambda kv: kv.repr().print())`
- **THEN** the output is `('a', 1)`

#### Scenario: A count that does not match is refused as before
- **WHEN** a program runs `[(1, 2, 3)].do(lambda a, b: a)`
- **THEN** a `TypeError` is raised reading `block expects 2 arguments, got 1`

#### Scenario: A list is not spread
- **WHEN** a program runs `[[1, 2]].do(lambda a, b: a)`
- **THEN** a `TypeError` is raised reading `block expects 2 arguments, got 1`

#### Scenario: A failure inside the spread block is reported alone
- **WHEN** a program runs `{"a": 1}.items().do(lambda k, v: v / 0)`
- **THEN** a `ZeroDivisionError` is raised reading `division by zero`, with no exception chained to it
