# Spec Delta

## MODIFIED Requirements

### Requirement: The float class converts a real number with from_number
The `float` class SHALL answer `from_number(x)` with a `Float` holding the
value of `x`, for any `x` that is an integer, a boolean or a float, or whose class
defines `__float__` or `__index__`, as Python 3.14's `float.from_number` does. A
subclass of `float` SHALL answer an instance of itself.

#### Scenario: An integer becomes a float
- **WHEN** a program sends `float.from_number(3)`
- **THEN** the answer prints `3.0` and is a `float`

#### Scenario: A boolean is the integer it stands for
- **WHEN** a program sends `float.from_number(True)`
- **THEN** the answer prints `1.0`

#### Scenario: A float is answered unchanged
- **WHEN** a program sends `float.from_number(2.5)`
- **THEN** the answer equals `2.5`

#### Scenario: A subclass answers itself
- **WHEN** a program defines `class Money(float)` and sends `Money.from_number(3)`
- **THEN** the answer is an instance of `Money`

#### Scenario: An object with a float value
- **WHEN** a class `A` defines `def __float__(self): return 1.5` and a program sends `float.from_number(A())`
- **THEN** the answer prints `1.5`
