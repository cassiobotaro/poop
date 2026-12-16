# decorators Specification

## Purpose

What a decorator is in a POOP program: any expression, on a method or a class, as in Python (ADR 259).

## Requirements

### Requirement: A decorator is any expression
A program SHALL be able to write any expression as a decorator on a method or
on a class, and the decorated name SHALL be bound to what the decorator
answers, as in Python.

#### Scenario: A property with a setter
- **WHEN** a program defines `@property def celsius(self)` and `@celsius.setter def celsius(self, value)` in a class, and runs `t.celsius = 25` and `t.celsius.print()`
- **THEN** it prints `25`

#### Scenario: A block as a decorator
- **WHEN** a program runs `twice = lambda f: (lambda self: f(self) * 2)` and defines `@twice def m(self): return 21` in class `C`, then runs `C().m().print()`
- **THEN** it prints `42`

#### Scenario: A cached method
- **WHEN** a program defines `@Functools.cache def slow(self, n): return n + 1` in class `C` and runs `C().slow(2).print()`
- **THEN** it prints `3`

### Requirement: The method decorators stay machinery
`staticmethod`, `classmethod` and `property` SHALL be accepted as bare names
in a decorator position and refused anywhere else (ADR 18).

#### Scenario: property read as a value
- **WHEN** a program contains `p = property`
- **THEN** validation fails with `property is forbidden here — it is class-definition machinery, usable only as a decorator (@property)`
