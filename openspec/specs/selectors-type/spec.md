# selectors-type Specification

## Purpose

Selectors, the injected class mirroring Python's selectors module, which watches sockets and files and answers the ones that are ready.

## Requirements

### Requirement: Selectors is reachable and has no instances
`Selectors` SHALL be in scope in every program with no import and SHALL refuse to be
instantiated.

#### Scenario: Instantiating it
- **WHEN** a program runs `Selectors()`
- **THEN** a `TypeError` is raised reading `Selectors has no instances — send its functions to the class, as in Selectors.DefaultSelector()`

### Requirement: A selector answers the objects registered
A selector SHALL answer, for each file that is ready, a key whose `fileobj` and
`data` are the very objects registered, and the events that are ready.

#### Scenario: A socket with something to read
- **WHEN** a program registers `a` of a `Socket.socketpair()` for `Selectors.EVENT_READ` with a block as its data, and the other end sends `b"x"`
- **THEN** `select(1)` answers one pair, whose key's `fileobj` is identical to `a` and whose `data` is the block

#### Scenario: What has no descriptor
- **WHEN** a program registers `"a"`
- **THEN** a `ValueError` is raised reading `Invalid file object: 'a'`

### Requirement: What is registered is a live mapping
`get_map` SHALL answer a read-only mapping from a file, or its descriptor, to
its key, which follows the selector, and `None` once the selector is closed.

#### Scenario: A file that is not registered
- **WHEN** a program sends `at` a socket that is not registered
- **THEN** a `KeyError` is raised

### Requirement: A program extends a selector
What a program's subclass overrides SHALL be sent where Python's selector sends
it, and a subclass of `Selectors.BaseSelector` SHALL answer `modify`, `get_key`
and `close` from the four messages it writes.

#### Scenario: modify registers again
- **WHEN** a subclass of `Selectors.SelectSelector` overrides `register` and `unregister` and is sent `modify` with other events
- **THEN** both overrides run
