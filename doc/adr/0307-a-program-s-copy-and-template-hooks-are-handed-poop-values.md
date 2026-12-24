# 307. A program's copy and template hooks are handed POOP values

Date: 2026-12-24

## Status

Accepted

Amends [147. Copy is an injected class mirroring the copy module](0147-copy-is-an-injected-class-mirroring-the-copy-module.md)

Amends [262. Printf-style formatting and format fields run as in Python](0262-printf-style-formatting-and-format-fields-run-as-in-python.md)

## Context

Python calls some of a class's methods itself and hands them its own values. Under POOP a program's method then held natives, which answer no message:

- `__deepcopy__` was handed `copy`'s memo as a native `dict`, and `Copy.deepcopy(x, memo)` refused to take one, so a class could not copy its parts under the same memo. ADR 147 gives as the reason that no POOP program defines `__deepcopy__`; one can, and Python called it.
- `__setstate__` was handed a native `dict`, `__reduce_ex__` a native `int`, and a `__getstate__` that answered a `dict` set attributes no read found.
- `"{0[a]}".format(obj)` handed `obj`'s `__getitem__` a native `str`.

A template also printed the value a program's class wraps, not what the class says: `f"{N(1)}"` for `class N(int)` with a `__str__` printed `1`, where Python prints what `__str__` answers.

## Decision

- `__deepcopy__`, `__getstate__`, `__setstate__`, `__reduce__` and `__reduce_ex__` are adapted where a program's class is built: what goes in is a POOP value, what comes out is what `copy` reads. The memo is a `dict` over `copy`'s own.
- `Copy.deepcopy(x, memo)` takes a memo, as Python's does.
- A template formats a program's object, or a value whose class writes `__str__`, `__repr__`, `__format__` or `__getitem__`, by asking it, and reads its fields by POOP's messages. An empty format spec prints the object, as Python's scalars do; a spec formats the value beneath.
- What `__reduce__` answers to `copy` is a `tuple` of two to six items; another shape is refused in POOP's words, not in those of `copy`'s internals.

## Consequences

- A Python class that customises its copy runs unchanged.
- The keys `copy` puts in the memo are identities, which a program reads as `int`s it has no other use for.
