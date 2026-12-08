## MODIFIED Requirements

### Requirement: UUID answers what Python's UUID answers
`Uuid.UUID` SHALL be built from one of `hex`, `bytes`, `bytes_le`, `fields`
or `int`, with an optional `version`, and SHALL answer every attribute of
Python's `uuid.UUID` but `is_safe` as a read-only attribute. It SHALL print
as its canonical text, compare, order and hash by value, and convert with
`str` and `int`.

#### Scenario: From text
- **WHEN** a program runs `Uuid.UUID("886313E1-3B8A-5372-9B90-0C9AEE199E5D").hex.print()`
- **THEN** it prints `886313e13b8a53729b900c9aee199e5d`

#### Scenario: A field cannot be assigned
- **WHEN** a program runs `u = Uuid.NIL` and `u.hex = "x"`
- **THEN** an `AttributeError` is raised reading `UUID computes #hex — it cannot be assigned; change the state it is computed from`

#### Scenario: Equality
- **WHEN** a program runs `(Uuid.UUID(int=0) == Uuid.NIL).print()`
- **THEN** it prints `True`

#### Scenario: int converts
- **WHEN** a program runs `int(Uuid.UUID(int=42)).print()`
- **THEN** it prints `42`
