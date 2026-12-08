# dataclasses-type Specification

## Purpose

The injected `dataclass`, `field`, `KW_ONLY`, `InitVar` and `Dataclasses`: what `@dataclass` generates in POOP, and the module's functions as messages of `Dataclasses`.

## Requirements

### Requirement: The dataclasses names are reachable
`dataclass`, `field`, `KW_ONLY`, `InitVar` and `Dataclasses` SHALL be in scope
in every program with no import, and none of them SHALL be rebindable.
`Dataclasses` SHALL hold every name in `dataclasses.__all__` and SHALL refuse
to be instantiated.

#### Scenario: Instantiating Dataclasses
- **WHEN** a program runs `Dataclasses()`
- **THEN** a `TypeError` is raised reading `Dataclasses has no instances — send its functions to the class, as in Dataclasses.asdict(point)`

#### Scenario: Shadowing a name
- **WHEN** a program contains `dataclass = 1`
- **THEN** validation fails

### Requirement: @dataclass generates what Python generates, in POOP
A class decorated with `@dataclass` SHALL get the `__init__`, `repr`,
comparisons and `hash` `dataclasses` generates for the options given. A
generated comparison SHALL answer a POOP `bool`, and the generated `repr`
SHALL also be the instance's `str` unless the class defines `__str__`.

#### Scenario: Construction and printing
- **WHEN** `@dataclass class Point(Object)` has `x: int` and `y: int = 0`, and a program runs `Point(1).print()`
- **THEN** it prints `Point(x=1, y=0)`

#### Scenario: Comparison
- **WHEN** `Point` is declared with `@dataclass(order=True)` and a program runs `(Point(0, 5) < Point(1)).print()`
- **THEN** it prints `True`

#### Scenario: A field is an attribute
- **WHEN** a program runs `Point(1).x.print()`
- **THEN** it prints `1`

#### Scenario: A frozen instance refuses assignment
- **WHEN** `Pin` is declared with `@dataclass(frozen=True)` and a program assigns `p.a = 2`
- **THEN** `Dataclasses.FrozenInstanceError`, an `AttributeError`, is raised reading `cannot assign to field 'a'`

#### Scenario: replace as a message
- **WHEN** a program runs `Point(1).replace(y=9).print()`
- **THEN** it prints `Point(x=1, y=9)`

### Requirement: The module's functions are messages of Dataclasses
`Dataclasses` SHALL answer `fields`, `asdict`, `astuple`, `replace`,
`is_dataclass` and `make_dataclass` with `dataclasses`' parameters, answering
POOP values, and SHALL refuse a wrong kind of argument in POOP's words.

#### Scenario: asdict
- **WHEN** a program runs `Dataclasses.asdict(Point(1)).print()` for a `Point` of `x` and `y`
- **THEN** it prints `{'x': 1, 'y': 0}`

#### Scenario: fields
- **WHEN** a program runs `Dataclasses.fields(Point).at(0).name.print()`
- **THEN** it prints `x`

#### Scenario: make_dataclass
- **WHEN** a program runs `Dataclasses.make_dataclass("M", ["a"])(1).print()`
- **THEN** it prints `M(a=1)`

#### Scenario: A wrong kind
- **WHEN** a program runs `Dataclasses.asdict(1)`
- **THEN** a `TypeError` is raised reading `#asdict expects a dataclass instance, got an int`
