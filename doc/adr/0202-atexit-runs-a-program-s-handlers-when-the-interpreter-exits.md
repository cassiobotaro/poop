# 202. Atexit runs a program's handlers when the interpreter exits

Date: 2026-12-09

## Status

Accepted

Amended by [235. An Atexit handler's exit does not stop the others](0235-an-atexit-handler-s-exit-does-not-stop-the-others.md)

## Context

A program that writes a summary when it ends, or removes what it made, wants the code to run however it ends: after its last line, or after an error stopped it. Python's `atexit` registers functions that run when the interpreter exits, last registered first. `import atexit` is refused (ADR 9).

The project owner asked for the standard library modules that fit POOP and were still left out, `atexit` among them, under the rules set for `Math` (ADR 94). `atexit` has no `__all__`; its documented names are `register(func, *args, **kwargs)`, which answers `func` so that it serves as a decorator, and `unregister(func)`, which drops every registration of `func`. A function that raises is reported as `Exception ignored in atexit callback` with Python's traceback, and the others still run.

POOP has no decorators: a program passes the block to `register`.

## Decision

`Atexit` is injected into every program beside the other injected classes. It has no instances. It is built as `Keyword` is (ADR 187): `register` and `unregister` are messages of the class.

- `register(block, *args, **kwargs)` keeps the block with its arguments and answers the block, as Python's answers the function.
- `unregister(block)` drops every registration of the block and answers none.

The blocks are kept in POOP's own list, and POOP registers one function with Python's `atexit` that runs the list, last first. So the blocks run when the interpreter exits, as in Python: after the program's last line, and after the report of an error that stopped it, which the CLI writes before the interpreter exits. A program the REPL runs registers blocks that run when the REPL exits.

Registering each block with Python's `atexit` directly was rejected: a failing block would be reported in Python's words, with a traceback through POOP's own frames. Running the list when `run_source` returns was rejected too: the blocks would run before the report of the error that ended the program, the reverse of Python's order. A block that fails is reported on standard error in POOP's words, `Exception ignored in an Atexit handler: ValueError: boom`, and the others still run.

## Consequences

- `import atexit` is answered with `import is forbidden — atexit is already in scope as Atexit, as in Atexit.register(lambda: "bye".print())`. The general sentence lists `Atexit`.
- A program's own class named `Atexit` is refused as a shadow of an injected name.
- The list belongs to the interpreter's process. A tool that runs several programs in one process, as POOP's tests do, runs the blocks of all of them when it exits; the tests run and clear the list themselves.
- `tests/test_types/test_atexit.py` holds `Atexit` to `atexit`'s public names.
