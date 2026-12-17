# 289. A builtin's name in an annotation is not a read of the builtin

Date: 2026-12-17

## Status

Accepted

Amends [273. An annotation takes Python's own notation](0273-an-annotation-takes-python-s-own-notation.md)

Amends [276. A name the program binds is its own, even a builtin's](0276-a-name-the-program-binds-is-its-own-even-a-builtin-s.md)

## Context

ADR 273 let an annotation be written in Python's notation, and `no_subscript` leaves annotations alone. The validators that refuse a builtin's name, `type`, `len`, `iter` and the rest, still read them: `def build(self, kind: type[Shape]) -> Shape` and a field `kind: type = Shape` were refused with `type() is forbidden — use obj.class_name() or polymorphism instead`, a sentence about a call the program never wrote. Python 3.15 does not evaluate an annotation unless something asks for it.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements.

## Decision

- A builtin's name in a parameter's annotation, a return annotation, the annotation of an annotated assignment, a type alias's value or a type parameter's bound or default is not refused.
- The value of an annotated assignment, a default and every other expression are still checked, as ADR 276 checks them.

## Consequences

- `cls: type` and `kind: type[Shape]` carry over from Python as they are.
- The builtins are still out of reach at run time, by the allow-list of ADR 40: an annotation that something evaluates finds a POOP class or answers as Python's lazy annotations do for a name it cannot resolve.
