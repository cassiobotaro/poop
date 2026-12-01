# 83. A program's class carries `__main__` once built

Date: 2026-11-30

## Status

Accepted

## Context

The executor binds `__name__` to `__poop__` in a program's builtins, so a class the program defines arrives at `PoopMeta.__new__` with that as its `__module__`. `PoopMeta.__new__` reads the marker to tell a program's class from a library one, and adapts the protocol slots of the first kind only (ADR 52). Nothing reads the marker after the class is built. `_reject_builtin` asks the opposite question, whether the module is `builtins`, which is where `cloak` puts every wrapper and every mirror.

CPython names a class in its sentences by module and qualified name, and leaves the module out when it is `builtins` or `__main__`. Run on 3.15, the same class under `__poop__`, `__main__` and `builtins` read `__poop__.A.__index__() must return an int` once and `A.__index__() must return an int` twice. A program met the marker in the first sentence it could reach: an object with `__eq__` and no `__hash__`, put in a set, read `cannot use '__poop__.A' as a set element (unhashable type: 'A')`. A class defined inside a method read `'__poop__.A.m.<locals>.B'`, where `B.name()` answers `B`.

`__module__` and `__qualname__` are dunders. `no_dunder_attribute` refuses a program the literal spelling and `_reject_dunder` the computed one, so a program can read neither.

## Decision

We will build a program's class with `__module__` set to `__main__` and `__qualname__` set to its name. `PoopMeta.__new__` still recognises the class by the `__poop__` it arrives with, and renames it after the marker has been read.

We considered three other ways and rejected each. Stripping `__poop__.` from a message in `poop_message` is the matching of another language's text that `poop/types/_message.py` keeps small. It would also rewrite a program's own string that holds the marker, and it leaves `<locals>` in place. Binding the executor's `__name__` to `__main__` would make the marker match any class a host script defines in its own `__main__`, where `__poop__` can only come from the executor. Setting the module to `builtins` would make `_reject_builtin` read a program's class as a POOP builtin and refuse `A.count = 5` on it.

## Consequences

Every sentence CPython composes about a program's class names it as `name()` does: `cannot use 'A' as a set element (unhashable type: 'A')`. A sentence CPython adds in a later version does the same without a change here.

A nested class is named without the classes and methods around it. The report still quotes the line.

A program's class claims a module it does not live in. Nothing in `poop/` looks a program's class up through its module, and a program cannot import the tools that do.

The arity sentence of a method keeps its path, as in `A.m.<locals>.B.n() takes 1 positional argument but 3 were given`. That name comes from the function, and ADR 45 covers it.

A class built by hand under `__poop__`, as `tests/test_types/test_meta.py` builds one, is renamed the same way.
