# 328. An exception answers args and add_note

Date: 2026-12-25

## Status

Accepted

Amends [25. `Error` wraps a caught exception and honours suppression](0025-error-wraps-a-caught-exception-and-honours-suppression.md)

Amends [63. Built exceptions have a POOP instance side](0063-built-exceptions-have-a-poop-instance-side.md)

Amends [134. Graphlib is an injected class mirroring the graphlib module](0134-graphlib-is-an-injected-class-mirroring-the-graphlib-module.md)

## Context

ADR 25 and ADR 63 refuse `args`, `add_note` and `with_traceback` on a caught error and on a built exception, because `BaseException` answered them with natives: `args` was a raw tuple that did not answer `print`.

A program loses what Python gives it there. A handler cannot read the parts an exception was built from unless the class stored each in a field, and it cannot say where an error happened without replacing it. ADR 134 had to write a `CycleError`'s cycle into its message for the same reason. ADR 286 makes a difference from Python a bug unless it guards introspection or the interpreter's internals, and `args` and `add_note` reach neither. `with_traceback` does: it takes and exposes a traceback, whose frames ADR 190 keeps from a program.

## Decision

- A caught error and a built exception answer `args`, an attribute (ADR 114), with a `Tuple` of POOP values. An exception CPython raised that is among them is a caught error. `args` may be assigned any collection.
- When the one argument is CPython's own sentence, `args` holds the words `message()` has for it, so no Python wording comes back through it.
- Both answer `add_note(text)`, which takes a `str` and answers `None`. The note is kept by the exception, so it survives `raise_()`. The uncaught report, `Traceback` and `Logging` print each note under the sentence. `message()`, `print()` and `repr()` leave notes out, as `str(e)` does in Python.
- `Graphlib.CycleError` carries Python's two arguments, the sentence and the cycle. Its message is unchanged.
- `with_traceback` stays refused on both sides. The exception classes keep refusing all three names, since each is an instance's to answer.

## Consequences

- An error POOP words itself carries that sentence as its one argument. `{}.at("b")` raises a `KeyError` whose `args` is `("dict has no key 'b'",)`, where Python's is `('b',)`, and a missing file's `args` is its sentence, where Python's is the number and the text. `errno`, `strerror` and `filename` still answer those parts.
- A program adds notes and cannot list them: Python's `__notes__` is a dunder, which ADR 33 bans. `Traceback.format_exception(e)` shows them.
- A program's exception class that has a method or a field named `args` or `add_note` replaces the mirror's on a built instance. A caught error answers its own.
