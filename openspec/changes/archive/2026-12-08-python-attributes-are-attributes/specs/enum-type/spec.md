## MODIFIED Requirements

### Requirement: The enum names are injected
Every program SHALL have `Enum`, `IntEnum`, `StrEnum`, `Flag`, `IntFlag` and
`auto` in scope, and a class that subclasses one of the five bases SHALL be an
enum whose class-body assignments are its members.

#### Scenario: Declaring an enum with auto
- **WHEN** a program runs `class Color(Enum):` with `RED = auto()` and `GREEN = auto()`, then `Color.GREEN.value.print()`
- **THEN** it prints `2`

#### Scenario: A member prints as the program writes it
- **WHEN** a program runs `Color.RED.print()`
- **THEN** it prints `Color.RED`

### Requirement: A member answers its name and value
A member SHALL answer the attributes `name`, a `str`, and `value`, its value
as a POOP value, read-only as in Python.

#### Scenario: name
- **WHEN** a program runs `Color.RED.name.upper().print()`
- **THEN** it prints `RED`

#### Scenario: A tuple value reaches the enum's __init__
- **WHEN** an enum `Planet` declares `EARTH = (5.97, 6.37)` and an `__init__(self, mass, radius)` that keeps both, and a program runs `Planet.EARTH.value.print()`
- **THEN** it prints `5.97 6.37`, and `__init__` received two `float`s

### Requirement: The class looks members up
An enum class SHALL answer a call with one value by the member holding it, and
SHALL answer `at`, `len`, `list`, `iter`, `do`, `contains` and `members`.

#### Scenario: Lookup by value
- **WHEN** a program runs `Color(1).print()`
- **THEN** it prints `Color.RED`

#### Scenario: A value no member holds
- **WHEN** a program runs `Color(5)`
- **THEN** it raises `ValueError` with `5 is not a valid Color`

#### Scenario: Lookup by name
- **WHEN** a program runs `Color.at("GREEN").print()`
- **THEN** it prints `Color.GREEN`

#### Scenario: Counting and walking
- **WHEN** a program runs `Color.len().print()` and `Color.do(lambda c: c.name.print())`
- **THEN** it prints `2`, then `RED` and `GREEN`

#### Scenario: The functional API
- **WHEN** a program runs `Animal = Enum("Animal", "ANT BEE")` and `Animal.BEE.value.print()`
- **THEN** it prints `2`
