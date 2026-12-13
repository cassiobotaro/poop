# 342. A decorator is any expression, as in Python

Date: 2026-12-13

## Status

Accepted

Amends [18. Class machinery is accepted only where it was argued for](0018-class-machinery-is-accepted-only-where-it-was-argued-for.md)

Amends [129. Functools is an injected class mirroring the functools module](0129-functools-is-an-injected-class-mirroring-the-functools-module.md)

Amends [130. dataclass is the one decorator a class takes](0130-dataclass-is-the-one-decorator-a-class-takes.md)

## Context

`no_decorator` accepted a bare `@staticmethod`, `@classmethod` or `@property` on a method and `@dataclass` on a class (ADRs 18 and 130), on the reasoning that a bare decorator is definition and a called or dotted one is a run-time operation. A Python program that wrote `@celsius.setter`, `@Functools.cache` or a decorator of its own was refused, and ADR 129 left `cached_property`, `partialmethod`, `singledispatchmethod` and `total_ordering` out because each needs the `@` position.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. A decorator is neither: `@d def m` is `m = d(m)`, a message sent to `d` with the method as its argument.

## Decision

A decorator is any expression on a method or a class, as in Python. `no_decorator` is removed.

- `staticmethod`, `classmethod` and `property` stay class-definition machinery: `no_class_machinery` still refuses them as bare names outside a `@`, so `property(getter)` is refused and `@property` is not. A dotted decorator such as `@celsius.setter` is an attribute of the property and is legal.
- `Functools.cache`, `lru_cache` and `singledispatch` bind their receiver when they decorate a method, as Python's do.
- `Functools` gains `cached_property`, `partialmethod`, `singledispatchmethod`, `total_ordering`, `WRAPPER_ASSIGNMENTS` and `WRAPPER_UPDATES`, so it holds every name in `functools.__all__`. `total_ordering` refuses a class with no ordering comparison in POOP's words, and the comparisons it fills in answer a POOP `Boolean`. `wraps` and `update_wrapper` work on a block.
- A class takes any decorator, `@dataclass` and `@dataclass(...)` among them.

## Consequences

- POOP runs 72 validators.
- ADR 18's distinction between definition and run time no longer governs the `@` position. It still governs the three method decorators as bare names elsewhere.
- A decorator that answers a native function makes a method that answers natives. A program's decorator is a block, and a block answers what its body answers.
- `Enum`'s `@unique` and `@verify` can now be written, and stay unmirrored until a program asks for them.
