# 277. A value a program's class holds is read before the class side

Date: 2026-12-14

## Status

Accepted

Amends [37. The class side is data descriptors on a type metaclass and refuses instance messages](0037-the-class-side-is-data-descriptors-on-a-type-metaclass-and-refuses-instance-messages.md)

Amended by [333. A field or an argument is the program's under any name](0333-a-field-or-an-argument-is-the-program-s-under-any-name.md)

Amended by [349. A class answers its own classmethod under any name](0349-a-class-answers-its-own-classmethod-under-any-name.md)

## Context

Every class answers `name`, `superclass`, `mro`, `repr`, `print`, `hash` and the rest of its class side, held as data descriptors on `PoopMeta` (ADR 37). A data descriptor on the metaclass is read before anything the class holds, so a class attribute under one of those names could never be read: `class A(Object): name = "x"` answered the class-side block to `A.name`, and a dataclass with `name: str = "anon"` built every instance with `name=<block>`, since `dataclasses` reads a field's default off the class. A dataclass with `name: str = field(default="x")` or `field(default_factory=list)` was refused outright, since `dataclasses` sets or removes the class attribute.

Python reads a class attribute off the class. The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements.

## Decision

- `class_side` is a non-data descriptor. `PoopMeta.__getattribute__` asks the class side first, as the data descriptor made Python do, unless the first class in the MRO that holds the name is one the program wrote and what it holds is a plain value, not a method, a descriptor or a block. That value is then the class's own attribute.
- A program's class may be given a plain value under a class-side name, by assignment or `set_attr`, and may lose one it holds itself. A method or a block is still refused there with `#name is answered by every class — it cannot be rebound`, and so is every write to a class POOP defines.
- To the type checker `class_side` is still a data descriptor, so `Foo.print` is typed as the class side.

## Consequences

- `@dataclass class Person: name: str = "anon"` and `Person.name` answer as in Python, and so do `superclass`, `print` and the other names, with `field(default=...)` and `default_factory`.
- `Foo.name()` answers the class's name wherever the class holds no value under it, a method of the same name included, as before.
