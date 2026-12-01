# protocol-slots Specification

## Purpose

What a program's class and CPython hand each other through the protocol slots
the class defines, and how a failure in that exchange is worded.

## Requirements

### Requirement: A class's format slot receives and answers POOP strings
A class that defines `__format__` SHALL receive the spec as a POOP `str` and
answer a POOP `str`, through `obj.format(spec)` and through a template field
alike. An answer that is not a `str` SHALL be refused by role, and a failure
the method raises itself SHALL reach the program as raised.

#### Scenario: The format message reaches the class's own formatting
- **WHEN** a class `A` defines `def __format__(self, spec): return "F" + spec.upper()` and a program runs `A().format("z").print()`
- **THEN** the output is `FZ`

#### Scenario: A template field reaches it too
- **WHEN** the same class is formatted with `"{:ab}".format(A()).print()`
- **THEN** the output is `FAB`

#### Scenario: An answer that is not a str
- **WHEN** a class `A` defines `def __format__(self, spec): return 5` and a program runs `A().format("z")`
- **THEN** a `TypeError` is raised reading `A's format must be a str, got an int`

#### Scenario: The same refusal from a template
- **WHEN** the same class is formatted with `"{:z}".format(A())`
- **THEN** a `TypeError` is raised reading `A's format must be a str, got an int`

#### Scenario: The method's own failure is not hidden
- **WHEN** a class `A` defines `def __format__(self, spec): return TypeError.raise_("mine")` and a program runs `A().format("z")`
- **THEN** a `TypeError` is raised reading `mine`

#### Scenario: A class without the slot keeps its refusal
- **WHEN** a class `A` defines no `__format__` and a program runs `A().format("z")`
- **THEN** a `TypeError` is raised reading `A takes no format spec — only a number, a string or bytes does`

### Requirement: A class's index slot answers a POOP integer
A class that defines `__index__` SHALL answer an `int` or a `bool` from it,
and every message that takes an integer SHALL read the object through that
answer. An answer of any other kind SHALL be refused by role.

#### Scenario: The object stands where an integer is expected
- **WHEN** a class `A` defines `def __index__(self): return 2` and a program runs `range(A()).print()`, `[1, 2, 3].at(A()).print()` and `("ab" * A()).print()`
- **THEN** the output is `range(0, 2)`, then `3`, then `abab`

#### Scenario: A bool answers its int side
- **WHEN** a class `A` defines `def __index__(self): return True` and a program runs `[1, 2, 3].at(A()).print()`
- **THEN** the output is `2`

#### Scenario: An answer that is not an integer
- **WHEN** a class `A` defines `def __index__(self): return "x"` and a program runs `range(A())`
- **THEN** a `TypeError` is raised reading `A's index must be an int, got a str`

#### Scenario: at reports the same refusal
- **WHEN** the same class is used in `[1, 2, 3].at(A())`
- **THEN** a `TypeError` is raised reading `A's index must be an int, got a str`

### Requirement: A wrong iterator is refused by role
A class whose `__iter__` answers a value that is not an iterator SHALL be
refused with a sentence naming the class and what it answered. When the answer
is a collection, the sentence SHALL say how to get an iterator from it.

#### Scenario: The collection itself, not its iterator
- **WHEN** a class `A` defines `def __iter__(self): return [1, 2]` and a program runs `list(A())`
- **THEN** a `TypeError` is raised reading `A's iteration must be an iterator, got a list — send it #iter`

#### Scenario: A value that is no collection
- **WHEN** a class `A` defines `def __iter__(self): return 5` and a program runs `list(A())`
- **THEN** a `TypeError` is raised reading `A's iteration must be an iterator, got an int`

#### Scenario: An iterator passes
- **WHEN** a class `A` defines `def __iter__(self): return [1, 2].iter()` and a program runs `list(A()).print()`
- **THEN** the output is `1 2`

### Requirement: A negative length is refused by role
A class whose `__len__` answers a negative `int` SHALL be refused with a
sentence naming the class and the value.

#### Scenario: A length below zero
- **WHEN** a class `A` defines `def __len__(self): return -1` and a program runs `A().len()`
- **THEN** a `ValueError` is raised reading `A's length must not be negative, got -1`

### Requirement: A refusal names a program's class as POOP names it
A sentence CPython composes about a program's class SHALL name the class by
its own name, without a module in front of it and without the path of the
classes and methods it was defined in.

#### Scenario: An unhashable object as a set element
- **WHEN** a class `A` defines `def __eq__(self, other): return True` and a program runs `{A()}`
- **THEN** a `TypeError` is raised reading `cannot use 'A' as a set element (unhashable type: 'A')`

#### Scenario: An unhashable object as a dict key
- **WHEN** the same class is used in `{A(): 1}`
- **THEN** a `TypeError` is raised reading `cannot use 'A' as a dict key (unhashable type: 'A')`

#### Scenario: A class defined inside a method
- **WHEN** a method `m` of a class `A` defines a class `B` with `def __eq__(self, other): return True` and runs `{B()}`
- **THEN** a `TypeError` is raised reading `cannot use 'B' as a set element (unhashable type: 'B')`

#### Scenario: A program's class still holds its own state
- **WHEN** a program defines `class A: pass` and runs `A.count = 5` and then `A.count.print()`
- **THEN** the output is `5`
