# 367. A Python object refuses a message in POOP's words

Date: 2026-12-14

## Status

Accepted

Amends [357. Typing mirrors Python's typing module](0357-typing-mirrors-python-s-typing-module.md)

## Context

What `typing` builds, a `TypeVar`, a type alias, `Typing.Optional`, is `typing`'s own object and answers no POOP message (ADR 357, ADR 358). A message sent to one was refused in CPython's words: `'typing.TypeAliasType' object has no attribute 'repr'`, `type object 'typing.Generic' has no attribute 'print'`, and, for a special form, the bare name `print`. Every POOP value refuses with `X does not understand #name`.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements.

## Decision

- `poop_message` reads an `AttributeError`'s own `obj` and `name`, which CPython sets on a failed lookup. When `obj` is neither a POOP value nor a POOP class, the refusal is `typing.TypeVar does not understand #print — it is typing's own object and answers no POOP message`.
- The object is named by its class's module and name, by the object's own repr when the class is private (`typing.Optional` for a `typing._SpecialForm`), and by the bare name for a builtin, whose owner is called Python.
- An `AttributeError` with no `obj`, such as one a program raises, keeps its text.

## Consequences

- A message to a `typing` object, or to any native a program reaches, is refused as a POOP value's is, naming what the object is and that it answers no POOP message.
- The exception stays an `AttributeError`, as in Python.
