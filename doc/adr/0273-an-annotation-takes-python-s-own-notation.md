# 273. An annotation takes Python's own notation

Date: 2026-12-13

## Status

Accepted

Amends [24. `Str` and `Dict` join the iterable mixin; subscripts follow the AST context](0024-str-and-dict-join-the-iterable-mixin-subscripts-follow-the-ast-context.md)

Amended by [275. Generic classes and type aliases are written as in Python](0275-generic-classes-and-type-aliases-are-written-as-in-python.md)

Amended by [289. A builtin's name in an annotation is not a read of the builtin](0289-a-builtin-s-name-in-an-annotation-is-not-a-read-of-the-builtin.md)

## Context

`no_subscript` refuses every `obj[key]`, because reading an entry is the message `at`. It refused annotations too, so `def total(self, xs: list[int]) -> int` and `count: dict[str, int] = {}` had no POOP spelling, though a subscript there reads no entry: it names a type. Python 3.15 does not evaluate an annotation unless something asks for it, as `dataclass` does. The owner chose to write generic types as Python writes them, in annotations only.

## Decision

- `no_subscript` leaves a parameter's annotation, a return annotation and the annotation of an annotated assignment alone. The value of an annotated assignment, a default and every other expression are still checked.
- Nothing else changes: `xs[0]` in a body is still refused with `at`.

## Consequences

- A typed Python method or dataclass carries over with its annotations as they are.
- `Typing`, with `Optional`, `Callable` and the rest, is the next step, so the names inside an annotation can be Python's too.
