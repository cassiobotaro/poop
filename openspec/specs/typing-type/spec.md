# typing-type Specification

## Purpose

`Typing`, the injected class that mirrors Python's `typing` module: the names an annotation reads, and the functions a program calls at run time (ADR 357).

## Requirements

### Requirement: An annotation reads typing's own names
Every name of `typing` that an annotation reads SHALL be `typing`'s own object
on `Typing`, so that whatever evaluates an annotation reads it as Python does.

#### Scenario: A class variable in a dataclass
- **WHEN** a program's dataclass declares `count: Typing.ClassVar[int] = 0` beside `x: int`
- **THEN** `Dataclasses.fields` names `x` alone, and `Point.count` answers `0`

#### Scenario: An optional field
- **WHEN** a dataclass declares `tag: Typing.Optional[str] = None` and the program creates it with no tag
- **THEN** it prints `tag=None`

### Requirement: The run-time functions answer as Python's do
`cast` and `assert_type` SHALL answer their value, `assert_never` SHALL raise
`AssertionError` with the value's representation cut at a hundred characters,
`reveal_type` SHALL write the value's class to standard error and answer the
value, `TYPE_CHECKING` SHALL be false, and `typing`'s decorators SHALL hand
back what they mark.

#### Scenario: Asserting an unreachable line
- **WHEN** a program runs `Typing.assert_never(3)`
- **THEN** an `AssertionError` is raised reading `Expected code to be unreachable, but got: 3`

#### Scenario: Revealing a type
- **WHEN** a program runs `Typing.reveal_type(3)`
- **THEN** `Runtime type is 'int'` is written to standard error and `3` is answered

#### Scenario: A type variable
- **WHEN** a program runs `str(Typing.TypeVar("B", bound=int, covariant=True)).print()`
- **THEN** it prints `+B`

### Requirement: Typing has no instances and keeps its refusals in POOP's words
`Typing` SHALL refuse to be instantiated, `import typing` SHALL be refused in
favour of it, a name that is not a string SHALL be refused as a `TypeError`
naming the message, and the readers of annotations SHALL not be understood.

#### Scenario: A name that is not a string
- **WHEN** a program runs `Typing.TypeVar(3)`
- **THEN** a `TypeError` is raised reading `#TypeVar's name must be a str, got an int`

#### Scenario: Reading annotations back
- **WHEN** a program sends `get_type_hints` or `get_origin` to `Typing`
- **THEN** it is refused with `Typing does not understand`

#### Scenario: Importing typing
- **WHEN** a program contains `import typing`
- **THEN** validation fails with `import is forbidden — typing is already in scope as Typing, as in count: Typing.Optional[int] = None`

### Requirement: Typing builds generic classes, protocols and typed records
`Typing.Generic`, `Typing.Protocol`, `Typing.runtime_checkable` and
`Typing.TypeAliasType` SHALL be `typing`'s own, a class that extends
`Typing.Generic` or `Typing.Protocol` SHALL be a POOP class,
`Typing.NamedTuple` SHALL build a POOP `namedtuple`, and `Typing.TypedDict`
SHALL build a class whose call answers a POOP `dict` (ADR 358).

#### Scenario: A generic class
- **WHEN** a program defines `class Stack(Typing.Generic[T])` and then `class IntStack(Stack[int])`
- **THEN** both are POOP classes, and an instance answers POOP's messages

#### Scenario: A runtime-checkable protocol
- **WHEN** a program decorates `class Shape(Typing.Protocol)` with `@Typing.runtime_checkable` and asks `isinstance` of a class that defines its methods
- **THEN** it answers `True`, as Python's does

#### Scenario: A NamedTuple class
- **WHEN** a program defines `class Point(Typing.NamedTuple)` with `x: int` and `y: int = 0`
- **THEN** `str(Point(1))` answers `Point(x=1, y=0)`

#### Scenario: A default before a field with none
- **WHEN** a `Typing.NamedTuple` class body gives `x` a default and `y` none
- **THEN** a `TypeError` is raised reading `Non-default namedtuple field y cannot follow default field x`

#### Scenario: A TypedDict class
- **WHEN** a program defines `class Movie(Typing.TypedDict)` and calls `Movie(title="Up")`
- **THEN** it answers a POOP `dict`, and `isinstance(d, Movie)` is refused with `TypedDict does not support instance and class checks`
