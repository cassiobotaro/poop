# simple-namespace-type Specification

## Purpose

`SimpleNamespace`, Python's `types.SimpleNamespace`: an object that holds the
attributes it is given.

## Requirements

### Requirement: SimpleNamespace holds what it is given
`SimpleNamespace` SHALL be in scope in every program with no import, SHALL be
built from names, a mapping or pairs, and SHALL read, assign and delete each as
an attribute, under any name.

#### Scenario: Built from names
- **WHEN** a program runs `SimpleNamespace(x=1, y=2).print()`
- **THEN** it prints `namespace(x=1, y=2)`

#### Scenario: A name a message has
- **WHEN** a program runs `SimpleNamespace({"name": "ana"}).name.print()`
- **THEN** it prints `ana`

#### Scenario: A name that is no str
- **WHEN** a program runs `SimpleNamespace({1: 2})`
- **THEN** a `TypeError` is raised reading `SimpleNamespace's names must be strs, got an int`

### Requirement: SimpleNamespaces are compared by what they hold
Two SHALL be equal when they hold equal values under the same names, and none
SHALL have a hash.

#### Scenario: Equal
- **WHEN** a program runs `(SimpleNamespace(a=1, b=2) == SimpleNamespace(b=2, a=1)).print()`
- **THEN** it prints `True`

### Requirement: The other mirrors take a SimpleNamespace
`Copy.replace` SHALL answer another with the changes, and `Pickle` SHALL write
one Python reads as `types.SimpleNamespace` and read Python's.

#### Scenario: Replacing
- **WHEN** a program runs `Copy.replace(SimpleNamespace(a=1), b=2).print()`
- **THEN** it prints `namespace(a=1, b=2)`

#### Scenario: Pickling
- **WHEN** a program runs `Pickle.loads(Pickle.dumps(SimpleNamespace(a=[1]))).print()`
- **THEN** it prints `namespace(a=[1])`
