# 275. Generic classes and type aliases are written as in Python

Date: 2026-12-13

## Status

Accepted

Amends [19. A class is built from its bases alone](0019-a-class-is-built-from-its-bases-alone.md)

Amends [273. An annotation takes Python's own notation](0273-an-annotation-takes-python-s-own-notation.md)

Amends [274. Typing mirrors Python's typing module](0274-typing-mirrors-python-s-typing-module.md)

Amended by [283. A generic class is called with its type arguments](0283-a-generic-class-is-called-with-its-type-arguments.md)

## Context

ADR 273 let an annotation be written in Python's notation and ADR 274 brought `Typing`, but a generic class still had no POOP form. `no_type_alias` refused `type X = int` and every PEP 695 type parameter, `no_subscript` refused `Generic[T]` and `Box[int]` in a base list, and `Typing` left out `Generic`, `Protocol`, `NamedTuple`, `TypedDict` and `TypeAliasType`. The project owner chose to follow Python here too: a type parameter names a type, as an annotation does, and reads no entry.

## Decision

Generic classes, protocols, typed records and type aliases are written as Python writes them.

- `no_type_alias` is gone: `type X = int`, `type X[T] = list[T]`, `class Box[T]`, `def m[T](self)`, `[*Ts]` and `[**P]` run as Python runs them.
- `no_subscript` leaves a class's bases, a type alias's value and a type parameter's bound and default alone, so `class Stack(Typing.Generic[T])` and `class IntStack(Stack[int])` are written as in Python. A subscript in a class body, a decorator or any other expression is still refused.
- `ClassTransformer` sends a class's explicit bases through `_poop_bases`, which adds `Object` when no base is a POOP class. A class that extends `Typing.Generic` or `Typing.Protocol` is a POOP class and answers POOP's messages. A protocol is given a protocol cloaked as `object` first, so `typing`'s rule that a protocol extends only protocols still holds.
- `Typing.Generic`, `Typing.Protocol` and `Typing.runtime_checkable` are `typing`'s own. `isinstance` with a runtime-checkable protocol answers as Python's does.
- `Typing.NamedTuple` builds a POOP `namedtuple`, from a class body's annotated fields or from a name and a list of pairs. A default before a field with none, a body that defines `__init__`, and a second base are refused with Python's sentences.
- `Typing.TypedDict` builds a class whose call answers a POOP `dict`, from a class body or a name and a dict. `isinstance` with it is refused, as in Python. `total=` stays out of the class statement, since ADR 19 still refuses a class keyword; `Typing.NotRequired` marks a key instead.
- `Typing.TypeAliasType` is `typing`'s own.
- The readers of annotations stay out, as ADR 274 decided: they are introspection.

## Consequences

A program that types its classes in Python carries over with `Typing.` before the `typing` names. What `typing` builds, a `TypeVar`, an alias, `Stack[int]`, is `typing`'s own object and answers no POOP message, as ADR 274 said of annotation names. A class that extends a native generic alias keeps that alias in its bases, and only the class itself is POOP's.
