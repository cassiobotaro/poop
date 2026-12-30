# enum-type Specification

## Purpose

`Enum`, `IntEnum`, `StrEnum`, `Flag`, `IntFlag` and `auto`, the six names a
program imports from Python's `enum` module, injected into every program: how
an enum is declared, and what an enum class and its members answer.

## Requirements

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

### Requirement: Mixed-in enums answer as their type
An `IntEnum` or `IntFlag` member SHALL be an `int`, and a `StrEnum` member a
`str`, printing as its value.

#### Scenario: IntEnum arithmetic
- **WHEN** `Prio(IntEnum)` declares `HIGH = 2` and a program runs `(Prio.HIGH + 1).print()`
- **THEN** it prints `3`

#### Scenario: StrEnum auto
- **WHEN** `Mode(StrEnum)` declares `READ = auto()` and a program runs `Mode.READ.print()`
- **THEN** it prints `read`

### Requirement: Flags combine
A `Flag` member SHALL combine with `|`, `&` and `^`, and SHALL answer
`contains`, `len`, `list`, `do` and `bit_invert`.

#### Scenario: Combining
- **WHEN** `Perm(Flag)` declares `R = 4`, `W = 2` and `X = 1`, and a program runs `(Perm.R | Perm.W).print()`
- **THEN** it prints `Perm.R|W`

#### Scenario: Membership
- **WHEN** a program runs `(Perm.R | Perm.W).contains(Perm.R).print()`
- **THEN** it prints `True`

#### Scenario: Inversion
- **WHEN** a program runs `Perm.R.bit_invert().print()`
- **THEN** it prints `Perm.W|X`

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

### Requirement: A flag has a boundary
A call that builds a flag SHALL take `boundary`, one of `Enum.STRICT`,
`Enum.CONFORM`, `Enum.EJECT` and `Enum.KEEP`, and the flag SHALL treat the bits
no member names as Python's does.

#### Scenario: Extra bits dropped
- **WHEN** a program runs `Flag("F", "A B", boundary=Enum.CONFORM)(9).print()`
- **THEN** it prints `F.A`

#### Scenario: Extra bits ejected
- **WHEN** a program runs `(Flag("F", "A B", boundary=Enum.EJECT)(9) + 1).print()`
- **THEN** it prints `10`

### Requirement: The bits of a flag are answered as numbers
`Enum.show_flag_values` SHALL answer the powers of two that make a flag or an
`int`, as a `list`, and SHALL refuse a negative number with `ValueError`.

#### Scenario: The bits of an int
- **WHEN** a program runs `Enum.show_flag_values(13).print()`
- **THEN** it prints `1 4 8`
