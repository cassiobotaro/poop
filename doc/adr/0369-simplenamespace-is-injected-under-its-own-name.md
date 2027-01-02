# 369. SimpleNamespace is injected under its own name

Date: 2027-01-02

## Status

Accepted

## Context

A program that wants an object with a few attributes writes a class or a `@dataclass`, which names its fields ahead of time. Data read at run time, as from `Json`, has the names it has. Python's `types.SimpleNamespace` is an object that holds what it is given. ADR 286 closed the list of mirrored modules, and a new name enters only when the project owner asks for it. The project owner asked for `types.SimpleNamespace`.

The rest of `types` is the classes of the interpreter's own objects, `FunctionType`, `CodeType`, `FrameType` and `ModuleType` among them, and `new_class`, `resolve_bases` and the others that build a class by hand. POOP guards introspection and the interpreter's internals (ADR 286).

## Decision

`SimpleNamespace` is injected into every program under Python's spelling, as the names of `collections` are (ADR 113). A Python program writes `from types import SimpleNamespace`, and a `Types` class holding one name would be a spelling no Python program uses. `import types` is refused in favour of it.

- It is built from names, a mapping or pairs, holds its attributes as an object of a program's own class does, and compares, prints and is replaced by `Copy.replace` as Python's is. It prints as `namespace(x=1)`, and a program's subclass by the subclass's name.
- An attribute is the program's under any name, `name` and `format` among them, and stands in front of the message, as an `Argparse.Namespace`'s does (ADR 333).
- `Pickle` writes one as Python's `types.SimpleNamespace` and reads Python's, and `Pprint` lays one out as Python's does.

## Consequences

A program can no longer bind the name `SimpleNamespace`.

A name that starts with an underscore is held and printed, and not read with a dot, as on every object of a program's (ADR 15).

`n.print()` calls the value held under `print`, where there is one. `f"{n}"` and `str(n)` still show the namespace.
