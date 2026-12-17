# 293. Register reads the class off an annotation

Date: 2026-12-17

## Status

Accepted

Amends [124. Functools is an injected class mirroring the functools module](0124-functools-is-an-injected-class-mirroring-the-functools-module.md)

## Context

ADR 124 has `register(cls, block)` add an implementation and `register(cls)` answer a block that takes one. Python's `register` has a third form: `@show.register` with no argument over `def show_int(self, x: int)` files the method under the class of its first annotated parameter. ADR 286 holds a mirror to answer as Python's module does. POOP refused this form with `#register expects a class, got a function`, so a class body copied from Python stopped at the decorator.

## Decision

- `register` on a `singledispatch` and on a `singledispatchmethod`, sent a method in place of a class, reads the class off the method's first annotated parameter other than `return`, and registers the method under it, as Python does.
- A method with no annotated parameter is refused: `#register expects a class, or a method whose first parameter is annotated with one, as in def show_int(self, x: int) — show_int has no annotation`.
- An annotation that is not one class, a union or a name nothing defines, is refused: `#register expects a class, or a method whose first parameter is annotated with one — show_n's annotation is not one class`.

## Consequences

- A `singledispatchmethod` written the way Python's documentation shows runs unchanged.
