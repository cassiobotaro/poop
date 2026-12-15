# 269. Abc mirrors Python's abc module

Date: 2026-12-13

## Status

Accepted

Amends [205. numbers, threading, inspect, wsgiref and turtle stay out](0205-numbers-threading-inspect-wsgiref-and-turtle-stay-out.md)

## Context

ADR 205 kept `abc` out with `inspect`, `ast` and `typing`, as a module that reaches into the interpreter's own objects. The project owner has since set the rule that POOP behaves as Python does, with stronger object orientation, and that the only refusals left are those that guard introspection and the interpreter's internals. An abstract class is an object-oriented tool, not introspection: a Python program writes `class Shape(ABC)` and `@abstractmethod` to say what a subclass must define.

## Decision

`Abc` is an injected class mirroring the `abc` module, and `import abc` is refused in favour of it.

- `Abc.ABC` is a base a program's class extends. A class whose methods marked with `@Abc.abstractmethod` are not all defined, by it or by a class it extends, cannot be created: `Shape()` is refused with `Shape is abstract and cannot be created — it has no implementation for #area`.
- `Abc.abstractmethod` marks a method, and also one under `classmethod` or `property`.
- `Abc.update_abstractmethods(cls)` reads again what a class leaves abstract after a method is added to it.
- `ABCMeta` is left out, since every POOP class has the one metaclass, and with it `register` and `get_cache_token`, which need it. The deprecated `abstractclassmethod`, `abstractstaticmethod` and `abstractproperty` are left out too: `abstractmethod` under the decorator says the same.
- `inspect`, `ast` and `typing` stay out under ADR 205.

## Consequences

- A Python class hierarchy with abstract bases carries over to POOP with `Abc`.
- A virtual subclass, which `ABCMeta.register` declares, has no POOP spelling.
