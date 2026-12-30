## ADDED Requirements

### Requirement: An enum is checked as it is defined
`Enum.unique` and `Enum.verify` SHALL answer the enum they are handed, or raise
the `ValueError` Python's raises. `Enum` alone SHALL answer the names of the
`enum` module.

#### Scenario: Two names for a value
- **WHEN** a program runs `Enum.unique(Enum("Size", {"S": 1, "SMALL": 1}))`
- **THEN** a `ValueError` is raised reading `duplicate values found in <enum 'Size'>: SMALL -> S`

#### Scenario: A value skipped
- **WHEN** a program runs `Enum.verify(Enum.CONTINUOUS)(Enum("V", {"A": 1, "B": 4}))`
- **THEN** a `ValueError` is raised reading `invalid enum 'V': missing values 2, 3`

#### Scenario: An enum of the program's
- **WHEN** a program runs `Color.unique`
- **THEN** it is refused as a message `Color` does not understand

### Requirement: A class body says what is a member
A value wrapped in `Enum.nonmember` SHALL be an attribute of the enum and no
member of it, and a method or a class under `Enum.member` SHALL be a member.

#### Scenario: A constant beside the members
- **WHEN** a `Level(Enum)` declares `LOW = 1` and `LIMIT = Enum.nonmember(10)`, and a program runs `Level.LIMIT.print()` and `Level.len().print()`
- **THEN** it prints `10` and `1`

#### Scenario: A method as a member
- **WHEN** a `Shape(Enum)` declares `square`, a method of one argument that answers its square, under `@Enum.member`, and a program runs `Shape.square.value(3).print()`
- **THEN** it prints `9`
