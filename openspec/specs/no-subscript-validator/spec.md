# no-subscript-validator Specification

## Purpose
`no_subscript`, which refuses `obj[key]` and names `at`, `at_put`, `slice` or
`pop` for what the program did; this spec records that an annotation, a base
list and a type alias are left alone.

## Requirements

### Requirement: An annotation takes Python's own notation
The validator SHALL leave a subscript in a parameter's annotation, a return
annotation or an annotated assignment's annotation alone, and SHALL still
refuse a subscript anywhere else (ADR 273).

#### Scenario: A typed method
- **WHEN** a program defines `def total(self, xs: list[int]) -> dict[str, int]: …`
- **THEN** validation passes

#### Scenario: An annotated assignment
- **WHEN** a program writes `count: dict[str, int] = {}`
- **THEN** validation passes

#### Scenario: The value of an annotated assignment
- **WHEN** a program writes `first: int = xs[0]`
- **THEN** validation fails with `subscript obj[key] is forbidden — use obj.at(key) instead`

### Requirement: A base list and a type alias take Python's own notation
The validator SHALL leave a subscript in a class's bases, a type alias's value
and a type parameter's bound or default alone, and SHALL still refuse one in a
class body or a decorator (ADR 275).

#### Scenario: A generic base
- **WHEN** a program defines `class IntStack(Stack[int])`
- **THEN** validation passes

#### Scenario: A type alias
- **WHEN** a program writes `type Pairs = list[tuple[int, int]]`
- **THEN** validation passes

#### Scenario: A subscript in a class body
- **WHEN** a program defines `class Box(Stack[int])` whose body writes `first = xs[0]`
- **THEN** validation fails with `subscript obj[key] is forbidden — use obj.at(key) instead`
