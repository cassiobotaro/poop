# 341. Weakref mirrors Python's weakref module

Date: 2026-12-13

## Status

Accepted

Amends [34. Only the exceptions POOP can reach are mirrored](0034-only-the-exceptions-poop-can-reach-are-mirrored.md)

Amends [288. numbers, threading, inspect, wsgiref and turtle stay out](0288-numbers-threading-inspect-wsgiref-and-turtle-stay-out.md)

## Context

A Python program keeps a cache or a registry that does not keep its objects alive with `weakref`, and `import weakref` was refused with the general sentence. ADR 34 left `ReferenceError` out because nothing in POOP could raise it.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

`Weakref` is an injected class mirroring the `weakref` module, and `import weakref` is refused in favour of it.

- `ref`, `WeakMethod`, `WeakKeyDictionary`, `WeakValueDictionary`, `WeakSet` and `finalize` each wrap Python's own, so the garbage collector treats a program's objects as it does in Python. An instance of a program's class can be referenced weakly, and an `int`, a `str`, a `list` or a `dict` cannot, as in Python.
- A callback block is sent the program's reference, and `getweakrefs` answers the references the program built, so a program never holds a native reference.
- The weak dictionaries answer every read message a `dict` answers, and their writes. A weak dictionary is not a `dict`, as in Python.
- `proxy` is Python's own proxy, which forwards every message, operators included, to its object.
- `ReferenceError` is mirrored under `Exception`, where CPython's tree puts it, since a proxy whose object is gone raises it.
- A reference's `__callback__` stays out, as every dunder attribute does.

## Consequences

A Python cache or registry that uses `weakref` carries over to POOP with `Weakref`, and a handler names `ReferenceError`.
