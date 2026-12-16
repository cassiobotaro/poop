# 244. Pickle names a program class as Python does

Date: 2026-12-13

## Status

Accepted

Amends [168. Pickle is an injected class mirroring part of the pickle module](0168-pickle-is-an-injected-class-mirroring-part-of-the-pickle-module.md)

## Context

ADR 168 wrote a program class as a reference, `class:` and its name, through `persistent_id`, because Python's writer looks a class up in the interpreter's own `__main__` before it names it, and the interpreter's `__main__` is not the program. Python's `pickle` reads such a reference only with a `persistent_load` of its own, so a pickle a POOP program wrote of its own instances could not be read by the Python program that defines the same classes, though ADR 168 writes those instances as Python writes them.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

- A class the program defines, its enums and the classes `namedtuple` built for it included (ADR 242), is written as Python writes a class of the script that runs: the global `__main__.Point`, by `STACK_GLOBAL` from protocol 4 and by `GLOBAL` below it. The class must still be found under its own name at the program's top level.
- `Pickle` writes with Python's own writer written in Python, whose `save_global` is a method POOP answers for the program's classes, in place of the one written in C, whose is not. That writer adds a note to whatever fails beneath it, and a POOP error answers no `add_note`, so what fails while it writes is carried past it unchanged.
- Data written with the reference before this decision is still read, and a program's `find_class` is asked about the reference as ADR 241 has it; a class written now reaches `find_class` as any global does.

## Consequences

- A Python program that defines `Point`, an enum `Color` or `P = namedtuple("P", ...)` in its script reads a POOP program's pickle of them, at any protocol.
- Writing is slower: Python's writer in Python does in Python what the one in C does in C.
- `tests/test_types/test_pickle.py` reads a POOP program's pickle with Python at protocols 0, 2 and 5.
