# Spec Delta

## ADDED Requirements

### Requirement: A base-resolution hook and an awaitable cannot be defined
The validator SHALL refuse a `def` in a class body whose name is
`__mro_entries__` or `__await__`.

#### Scenario: A base-resolution hook is refused
- **WHEN** a class body contains `def __mro_entries__(self, bases):`
- **THEN** validation fails with `defining __mro_entries__ is forbidden — a class is built from its bases alone`

#### Scenario: An awaitable is refused
- **WHEN** a class body contains `def __await__(self):`
- **THEN** validation fails with `defining __await__ is forbidden — only a coroutine is awaited; an async method answers one`
