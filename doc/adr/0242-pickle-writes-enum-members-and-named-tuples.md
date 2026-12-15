# 242. Pickle writes enum members and named tuples

Date: 2026-12-13

## Status

Accepted

Amends [168. Pickle is an injected class mirroring part of the pickle module](0168-pickle-is-an-injected-class-mirroring-part-of-the-pickle-module.md)

## Context

ADR 168 refused, in `dumps`, a named tuple and an instance of a program class built over a builtin. A member of a program's `Enum` is such an instance, so `Pickle.dumps(Color.RED)` raised `cannot pickle a Color`, and so did `Pickle.dumps(P(1, 2))` for `P = namedtuple("P", ["x", "y"])`. Python pickles both: an enum member as its class called with its value, which answers the member itself, and a named tuple as its class made with its items. `Shelve`, which writes through `Pickle`, refused them too.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

- A member of a program's enum, `Enum`, `IntEnum`, `StrEnum`, `Flag` or `IntFlag`, is written as Python writes it: its class, by its name, called with its value. Loading calls the class the running program defines under that name, so what comes back is that program's member, `is_identical` to it.
- An instance of a class `namedtuple` built is written as its class, by its name, called with its items, and comes back as an instance of the class the running program holds under that name. The class itself is written by its name, as a program class is.
- The class must be found under its own name at the program's top level, as a program class must; a named tuple class made inside a block is refused, with `cannot pickle the class Inner — only a class the program defines at its top level is found again by name`.
- Data CPython writes for `__main__.P(1, 2)`, by `NEWOBJ`, and for an enum member of `__main__` loads as the running program's.

## Consequences

- `Pickle.dumps(Color.RED)` and `Pickle.dumps(P(1, 2))` are written, and `Shelve` keeps them.
- `tests/test_types/test_pickle.py` holds enum members, a named tuple and their classes both ways, CPython's bytes for each, and a named tuple class that is not at the top level.
