# 233. Reprlib is an injected class mirroring part of the reprlib module

Date: 2026-12-08

## Status

Accepted

Amended by [291. A decorator a mirror holds answers a block a program sends the target](0291-a-decorator-a-mirror-holds-answers-a-block-a-program-sends-the-target.md)

## Context

A POOP program that logs a value too long to read whole prints all of it, and `import reprlib` is refused (ADR 9).

The project owner asked for `reprlib` under the rules set for `Math` (ADR 94). `reprlib.__all__` holds `repr`, the class `Repr` whose limits are attributes, and the decorator `recursive_repr`. `Repr` shortens a value by dispatching on the name of its Python type, through methods a Python subclass adds as `repr_TYPE`.

Every class answers `repr()` class-side with its own name (ADR 37), and a class-side message is found before the class's own entry, as `Operator` found with `not_` (ADR 128).

## Decision

`Reprlib` is injected into every program beside the other injected classes. It has no instances. It is built as `Pprint` is (ADR 153).

- `Reprlib.repr(x)` answers a `str`: the text Python's `reprlib.repr` answers for `x`'s Python twin, so a POOP `list` is shortened as a Python list is. `Reprlib`'s metaclass answers `repr`, as `Operator`'s answers `not_`, so on `Reprlib` it takes a value.
- `Repr(**limits)` answers a POOP type whose limits, `maxlevel` to `maxother`, `fillvalue` and `indent`, are attributes, read and assigned as Python's are (ADR 115). It answers `repr(x)` and `repr1(x, level)`.
- A value crosses to its twin with a memo, so a `list` or a `Dict` that holds itself crosses as one that holds itself, and is shortened as Python's is: `[1, [1, [...]]]`.

Left out:

- `recursive_repr`, a decorator, which POOP bans.
- The `repr_TYPE` methods a Python subclass of `Repr` adds: a POOP class cannot extend a library type's dispatch.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `Reprlib.Repr(maxlist="a")` answers `#Repr's maxlist must be an int, got a str`.

## Consequences

- `import reprlib` is answered with `import is forbidden — reprlib is already in scope as Reprlib, as in Reprlib.repr(xs)`. The general sentence lists `Reprlib` among the injected names.
- A program's own class named `Reprlib` is refused as a shadow of an injected name.
- `Reprlib.repr()` with no argument is refused for the missing value; `Reprlib.name()` still answers `Reprlib`. A `Repr` answers `repr(x)` as Python's does, so `r.repr()` with no value is refused too.
- `tests/test_types/test_reprlib.py` holds `Reprlib` to `reprlib.__all__` less `recursive_repr`: a name a later Python adds fails it until `Reprlib` answers it.
