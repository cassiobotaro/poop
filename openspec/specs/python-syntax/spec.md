# python-syntax Specification

## Purpose

Python syntax that POOP once refused and now runs as Python does, under the
project owner's rule that POOP behaves as Python does and guards only
introspection and the interpreter's internals.

## Requirements

### Requirement: A walrus binds a name and answers its value
A program SHALL be able to write `(name := value)`, which binds `name` in the
scope it is written in and answers `value`, as in Python (ADR 343). A walrus
SHALL NOT rebind a POOP builtin or namespace name, as an assignment cannot.

#### Scenario: At the top of a program
- **WHEN** a program runs `(n := 10).print()` and then `(n + 1).print()`
- **THEN** it prints `10` and `11`

#### Scenario: Inside a block
- **WHEN** a program runs `f = lambda x: (y := x * 2) + y` and `f(3).print()`
- **THEN** it prints `12`

#### Scenario: A POOP name
- **WHEN** a program contains `(Object := 5)`
- **THEN** validation fails with `'Object' is a POOP builtin name; it cannot be rebound`
