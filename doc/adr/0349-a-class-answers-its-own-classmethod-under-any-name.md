# 349. A class answers its own classmethod under any name

Date: 2026-12-27

## Status

Accepted

Amends [277. A value a program's class holds is read before the class side](0277-a-value-a-program-s-class-holds-is-read-before-the-class-side.md)

## Context

ADR 277 reads a plain value a program's class holds before the class side, and leaves every method behind it. A `@classmethod` or a `@staticmethod` is a method, so one named as a class-side message was never reached through its class: with `@staticmethod def hash(text)`, `Shape.hash("x")` answered `hash() takes 1 positional argument but 2 were given`, while `Shape().hash("x")` answered the program's. `name`, `print`, `format`, `dir`, `get_attr` and the others behaved alike.

A method written for an object is another matter. `class Dog: def print(self): ...` is about its objects, and `Dog.print()` still prints the class.

Python answers the class's own classmethod under any name.

## Decision

A `@classmethod` or a `@staticmethod` in a class the program wrote is read before the class side, on the terms ADR 277 set for a plain value: the first class in the MRO that holds the name decides.

An instance method under a class-side name stays behind it.

## Consequences

- `Shape.name()`, `Shape.hash("x")` and `super().dir()` inside a classmethod answer what the program wrote, and a subclass inherits them.
- A class with its own `name` classmethod no longer tells its name through `name()`. The library reads a class's name off the class itself, never by sending `name` or `class_name`, so its own texts and refusals do not change.
