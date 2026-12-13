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

### Requirement: del removes a name or an attribute
A program SHALL be able to write `del name` and `del obj.attribute`, with
several targets removed from left to right, as in Python (ADR 344). A failed
removal SHALL be refused in POOP's words, and `del` of a name POOP binds SHALL
be refused at validation, as rebinding it is. `del obj[key]` SHALL be refused
with `pop` as its substitute.

#### Scenario: An attribute and a name
- **WHEN** a method runs `del self.x` and then `self.has_attr("x").print()`
- **THEN** it prints `False`

#### Scenario: An attribute that is not there
- **WHEN** a program runs `del c.nope` on an instance of its class `C`
- **THEN** it fails with `C has no attribute 'nope' to remove`

#### Scenario: A value
- **WHEN** a program runs `del [1].append`
- **THEN** it fails with `list is a value — it holds no state of its own; only an object of a class you defined can be given one`

#### Scenario: A POOP name
- **WHEN** a program contains `del Object`
- **THEN** validation fails with `'Object' is a POOP builtin name; it cannot be deleted`

#### Scenario: An entry of a collection
- **WHEN** a program contains `del d["a"]`
- **THEN** validation fails with `del obj[key] is forbidden — use obj.pop(key) instead`
