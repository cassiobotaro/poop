## REMOVED Requirements

### Requirement: The generators that need nothing from the host are messages
**Reason**: `uuid1`, `uuid6` and `getnode` are mirrored (ADR 290).
**Migration**: replaced by *Every generator is a message*.

## ADDED Requirements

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
