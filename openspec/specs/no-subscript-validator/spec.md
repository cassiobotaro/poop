# no-subscript-validator Specification

## Purpose
`no_subscript`, which refuses `obj[key]` and names `at`, `at_put`, `slice` or
`pop` for what the program did; this spec records that an annotation is left
alone.

## Requirements

### Requirement: An annotation takes Python's own notation
The validator SHALL leave a subscript in a parameter's annotation, a return
annotation or an annotated assignment's annotation alone, and SHALL still
refuse a subscript anywhere else (ADR 356).

#### Scenario: A typed method
- **WHEN** a program defines `def total(self, xs: list[int]) -> dict[str, int]: …`
- **THEN** validation passes

#### Scenario: An annotated assignment
- **WHEN** a program writes `count: dict[str, int] = {}`
- **THEN** validation passes

#### Scenario: The value of an annotated assignment
- **WHEN** a program writes `first: int = xs[0]`
- **THEN** validation fails with `subscript obj[key] is forbidden — use obj.at(key) instead`
