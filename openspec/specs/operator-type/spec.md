# operator-type Specification

## Purpose

`Operator`, the injected class that mirrors Python's `operator` module: its
functions as class-side messages, its three getter classes, and what each
refuses.

## Requirements

### Requirement: Operator is reachable and has no instances
`Operator` SHALL be in scope in every program with no import, SHALL answer
`Operator` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Operator.name().print()`
- **THEN** it prints `Operator`

#### Scenario: Instantiating it
- **WHEN** a program runs `Operator()`
- **THEN** a `TypeError` is raised reading `Operator has no instances — send its functions to the class, as in Operator.add(1, 2)`

#### Scenario: Shadowing it
- **WHEN** a program contains `Operator = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every operator function is reachable on Operator
`Operator` SHALL answer every name in Python 3.15's `operator.__all__` under
the same name and parameters.

#### Scenario: A kept operator
- **WHEN** a program runs `[1, 2, 3].reduce(0, Operator.add).print()`
- **THEN** it prints `6`

#### Scenario: An in-place operator on a list
- **WHEN** a program runs `xs = [1]`, `Operator.iadd(xs, [2])` and `xs.print()`
- **THEN** it prints `1 2`

#### Scenario: A replaced operator sends its message
- **WHEN** a program runs `Operator.neg(3).print()` and `Operator.getitem([1, 2], 1).print()`
- **THEN** it prints `-3` and `2`

#### Scenario: is_none takes an operand
- **WHEN** a program runs `Operator.is_none(None).print()`
- **THEN** it prints `True`

### Requirement: The getters are callables a message takes as a block
`attrgetter`, `itemgetter` and `methodcaller` SHALL be classes reachable on
`Operator`, whose instances take one argument and go wherever a block goes.

#### Scenario: Sorting by an item
- **WHEN** a program runs `[("b", 2), ("a", 1)].sorted(key=Operator.itemgetter(1)).print()`
- **THEN** it prints `('a', 1) ('b', 2)`

#### Scenario: Calling a message
- **WHEN** a program runs `Operator.methodcaller("replace", "a", "b")("aa").print()`
- **THEN** it prints `bb`

#### Scenario: Printing a getter
- **WHEN** a program runs `Operator.itemgetter(1).print()`
- **THEN** it prints `<itemgetter>`

### Requirement: A wrong argument is refused
A wrong kind of argument SHALL be refused as a `TypeError` in POOP's words; a
receiver that lacks the replacing message SHALL be refused as any send is.

#### Scenario: concat on a number
- **WHEN** a program runs `Operator.concat(1, 2)`
- **THEN** a `TypeError` is raised reading `#concat expects a sequence, got an int`

#### Scenario: neg on a list
- **WHEN** a program runs `Operator.neg([1])`
- **THEN** an `AttributeError` is raised reading `list does not understand #negated`

#### Scenario: A getter called with two arguments
- **WHEN** a program runs `Operator.itemgetter(1)(1, 2)`
- **THEN** a `TypeError` is raised reading `itemgetter expected 1 argument, got 2`
