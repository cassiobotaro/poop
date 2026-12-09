# uuid-type Specification

## Purpose

`Uuid`, the injected class that mirrors Python's `uuid` module: the
generators that need nothing from the host as class-side messages, its
constants as attributes, and the `UUID` type it answers.

## Requirements

### Requirement: Uuid is reachable and has no instances
`Uuid` SHALL be in scope in every program with no import, SHALL answer `Uuid`
to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Uuid.name().print()`
- **THEN** it prints `Uuid`

#### Scenario: Instantiating it
- **WHEN** a program runs `Uuid()`
- **THEN** a `TypeError` is raised reading `Uuid has no instances — send its functions to the class, as in Uuid.uuid4()`

### Requirement: The constants are attributes
`Uuid` SHALL answer the four namespaces, `NIL` and `MAX` as `UUID`
attributes, and the four variant names as `str` attributes.

#### Scenario: A namespace
- **WHEN** a program runs `Uuid.NAMESPACE_URL.print()`
- **THEN** it prints `6ba7b811-9dad-11d1-80b4-00c04fd430c8`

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

### Requirement: Refusals
A wrong kind of argument SHALL be refused in POOP's words, and a wrong value
SHALL raise `uuid`'s sentence as the mirror of the exception it raises.

#### Scenario: A namespace that is not a UUID
- **WHEN** a program runs `Uuid.uuid5("ns", "x")`
- **THEN** a `TypeError` is raised reading `#uuid5's namespace must be a UUID, got a str`

#### Scenario: Malformed text
- **WHEN** a program runs `Uuid.UUID("nope")`
- **THEN** a `ValueError` is raised reading `badly formed hexadecimal UUID string`

### Requirement: Every generator is a message
`Uuid` SHALL answer `uuid1`, `uuid3`, `uuid4`, `uuid5`, `uuid6`, `uuid7` and
`uuid8` with Python's parameters, each answering a `UUID`, and `getnode`,
answering the host's hardware address as an `int`.

#### Scenario: A name-based UUID
- **WHEN** a program runs `Uuid.uuid5(Uuid.NAMESPACE_DNS, "python.org").print()`
- **THEN** it prints `886313e1-3b8a-5372-9b90-0c9aee199e5d`

#### Scenario: A random UUID
- **WHEN** a program runs `Uuid.uuid4().version.print()`
- **THEN** it prints `4`

#### Scenario: A time-based UUID with a node
- **WHEN** a program runs `Uuid.uuid1(node=1, clock_seq=2).node.print()`
- **THEN** it prints `1`

### Requirement: SafeUUID is an enum and is_safe one of its members
`Uuid.SafeUUID` SHALL be an enum of `safe`, `unsafe` and `unknown`, with
Python's values, and `UUID.is_safe` SHALL answer one of its members.

#### Scenario: A UUID made without the platform
- **WHEN** a program runs `Uuid.uuid4().is_safe.print()`
- **THEN** it prints `SafeUUID.unknown`
