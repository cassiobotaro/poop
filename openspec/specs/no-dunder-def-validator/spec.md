# no-dunder-def-validator Specification

## Purpose
A user class defines only the dunder methods POOP can honour as messages; the
slots that would rewire attribute lookup, class creation or descriptors are
refused with their substitute named.

## Requirements

### Requirement: Lookup and creation dunders cannot be defined
The validator SHALL refuse a `def` in a class body whose name is
`__getattribute__`, `__getattr__`, `__setattr__`, `__delattr__`, `__new__`,
`__init_subclass__`, `__set_name__`, `__class_getitem__`, `__get__`,
`__set__`, `__delete__`, `__dir__` or `__subclasshook__`.

#### Scenario: Rewiring every message is refused
- **WHEN** a class body contains `def __getattribute__(self, name):`
- **THEN** validation fails with `defining __getattribute__ is forbidden — it is Python's lookup protocol; define does_not_understand(self, name) for the messages the class does not answer`

#### Scenario: The fallback hook has a POOP spelling
- **WHEN** a class body contains `def __getattr__(self, name):`
- **THEN** validation fails with `defining __getattr__ is forbidden — define does_not_understand(self, name) instead`

#### Scenario: A creation hook is refused
- **WHEN** a class body contains `def __init_subclass__(cls):`
- **THEN** validation fails with `defining __init_subclass__ is forbidden — a class is built from its bases alone`

#### Scenario: A descriptor slot is refused
- **WHEN** a class body contains `def __set_name__(self, owner, name):`
- **THEN** validation fails with `defining __set_name__ is forbidden — a POOP object is reached by messages, not by descriptors`

### Requirement: Protocol slots a class may satisfy stay legal
The validator SHALL leave `__init__`, `__str__`, `__repr__`, `__bool__`,
`__hash__`, `__len__`, `__call__`, `__iter__`, `__next__`, `__enter__`,
`__exit__`, the six comparison slots and every binary, reflected, in-place
and unary operator slot untouched.

#### Scenario: The documented slots pass
- **WHEN** a class body defines `__init__`, `__eq__`, `__lt__`, `__add__`, `__radd__`, `__neg__`, `__str__`, `__enter__` and `__exit__`
- **THEN** this validator reports nothing and the program runs as before

### Requirement: Only the dunders Python awaits may be async
The validator SHALL refuse an `async def` in a class body whose name is a
dunder other than `__call__`, `__anext__`, `__aenter__` and `__aexit__`,
since Python calls the others without awaiting them, except an `__aiter__`
that yields, which answers an async generator (ADR 267).

#### Scenario: An async __str__
- **WHEN** a class body contains `async def __str__(self): return "x"`
- **THEN** validation fails with `async def __str__ is forbidden — Python calls __str__ without awaiting it; only __call__, __anext__, __aenter__ and __aexit__ may be async, and __aiter__ when it yields`

#### Scenario: An async __init__
- **WHEN** a class body contains `async def __init__(self): pass`
- **THEN** validation fails with `async def __init__ is forbidden — Python calls __init__ without awaiting it; only __call__, __anext__, __aenter__ and __aexit__ may be async, and __aiter__ when it yields`

#### Scenario: The four that may be async
- **WHEN** a class body defines `async def __call__`, `async def __anext__`, `async def __aenter__` and `async def __aexit__`
- **THEN** this validator reports nothing

#### Scenario: An async __aiter__ that yields
- **WHEN** a class body contains `async def __aiter__(self): yield 1`
- **THEN** this validator reports nothing, and an `async def __aiter__` that does not yield is refused with the message above

### Requirement: A base-resolution hook and an awaitable cannot be defined
The validator SHALL refuse a `def` in a class body whose name is
`__mro_entries__` or `__await__`.

#### Scenario: A base-resolution hook is refused
- **WHEN** a class body contains `def __mro_entries__(self, bases):`
- **THEN** validation fails with `defining __mro_entries__ is forbidden — a class is built from its bases alone`

#### Scenario: An awaitable is refused
- **WHEN** a class body contains `def __await__(self):`
- **THEN** validation fails with `defining __await__ is forbidden — only a coroutine is awaited; an async method answers one`
