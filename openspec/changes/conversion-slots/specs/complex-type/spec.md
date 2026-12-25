# Spec Delta

## MODIFIED Requirements

### Requirement: The complex class converts a number with from_number
The `complex` class SHALL answer `from_number(x)` with a `Complex` holding the
value of `x`, for any `x` that is an integer, a boolean, a float or a complex,
or whose class defines `__complex__`, `__float__` or `__index__`, as Python
3.14's `complex.from_number` does. A subclass of `complex` SHALL answer an
instance of itself.

#### Scenario: A float becomes a complex
- **WHEN** a program sends `complex.from_number(2.5)`
- **THEN** the answer prints `(2.5+0j)`

#### Scenario: A complex is answered unchanged
- **WHEN** a program sends `complex.from_number(1j)`
- **THEN** the answer equals `1j`

#### Scenario: A boolean is the integer it stands for
- **WHEN** a program sends `complex.from_number(True)`
- **THEN** the answer prints `(1+0j)`

#### Scenario: An object with a complex value
- **WHEN** a class `A` defines `def __complex__(self): return 1j` and a program sends `complex.from_number(A())`
- **THEN** the answer prints `1j`
