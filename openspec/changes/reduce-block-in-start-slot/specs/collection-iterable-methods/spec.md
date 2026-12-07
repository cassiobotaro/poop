# Spec Delta

## ADDED Requirements

### Requirement: reduce names the start value when the block is written alone
When `reduce` is sent one argument and that argument is a block, the refusal
SHALL say that the start value comes first, rather than that the block is
missing.

#### Scenario: A lone block
- **WHEN** a program runs `[1, 2].reduce(lambda a, b: a + b)`
- **THEN** a `TypeError` is raised reading `#reduce takes a start value first, then the block — write .reduce(start, lambda a, b: …)`

#### Scenario: A lone start value keeps its refusal
- **WHEN** a program runs `[1, 2].reduce(0)`
- **THEN** a `TypeError` is raised reading `#reduce expects a block, got nothing — write .reduce(lambda a, b: …)`
