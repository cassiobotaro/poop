# 158. Contextlib is an injected class mirroring part of the contextlib module

Date: 2026-12-08

## Status

Accepted

Amended by [170. Contextlib.AsyncExitStack is entered with AsyncWith](0170-contextlib-async-exit-stack-is-entered-with-asyncwith.md)

Amended by [265. Contextlib.contextmanager turns a generator into a manager](0265-contextlib-contextmanager-turns-a-generator-into-a-manager.md)

Amended by [268. Contextlib.asynccontextmanager and aclosing are entered with AsyncWith](0268-contextlib-asynccontextmanager-and-aclosing-are-entered-with-asyncwith.md)

## Context

`With` (ADR 26) enters the managers POOP's library types answer: a `File`, a `ZipFile`, a `Connection`. A program that ignores one expected failure, runs a step in another directory, captures what it prints or closes several files together has no spelling for it, and `import contextlib` is refused (ADR 9).

`contextlib.__all__` holds two kinds of names. `suppress`, `closing`, `nullcontext`, `chdir`, `redirect_stdout`, `redirect_stderr`, `ExitStack`, `aclosing` and `AsyncExitStack` are managers a program builds and enters. `contextmanager` and `asynccontextmanager` turn a generator function into a manager, `ContextDecorator` makes a manager a decorator, and `AbstractContextManager` and `AbstractAsyncContextManager` are the bases a Python class inherits to become one. POOP bans `yield` and the decorators a program writes, and a POOP class cannot define the protocol's methods.

The project owner chose to mirror the managers and leave out `contextmanager`, `asynccontextmanager` and `ContextDecorator`.

## Decision

`Contextlib` is injected into every program beside the other injected classes. It has no instances. Its managers are POOP types reached as attributes of the class, built by calling them, and entered by `With`.

- `suppress(*exceptions)` takes POOP's exception classes and drops a failure of one of them; `With`'s `do` then answers `None`, as it does when any manager drops a failure.
- `closing(thing)` hands the body `thing` and sends it `close` when the body ends; `nullcontext(enter_result)` hands the body `enter_result`, or `None`.
- `chdir(path)` takes a `str` or a `Path`; the disk is reached with no sandbox, as `Path` reaches it (ADR 111).
- `redirect_stdout` and `redirect_stderr` take a `File` opened as text and hand it to the body; what the body prints is written to it.
- `ExitStack` answers `enter_context`, `push`, `callback`, `pop_all` and `close`, and `With` closes it when the body ends. `push` takes a manager or a block over `kind, error, trace`, handed what `Try` hands a handler (the failure's class, the error, and `None` for the trace), whose answer says whether the failure is dropped.
- A manager handed a failure by `ExitStack` sees the failure's POOP class, as one `With` enters does, so `suppress(ZeroDivisionError)` drops it either way.

Left out:

- `contextmanager`, `asynccontextmanager` and `ContextDecorator`, which need `yield` or a decorator.
- `aclosing`, which closes an async generator; POOP has no way to write one.
- `AbstractContextManager` and `AbstractAsyncContextManager`, the bases of a Python class that defines the protocol, which a POOP class cannot.
- `AsyncExitStack`. Its async half fits `AsyncWith`, and is left for a later change rather than built with this one.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `Contextlib.suppress(5)` answers `#suppress expects exception classes, got an int`.

## Consequences

- `import contextlib` is answered with `import is forbidden — contextlib is already in scope as Contextlib, as in Contextlib.suppress(KeyError)`. The general sentence lists `Contextlib` among the injected names.
- A program's own class named `Contextlib` is refused as a shadow of an injected name.
- A program still cannot write its own manager; it composes the library's managers and blocks with `ExitStack`.
- `tests/test_types/test_contextlib.py` holds `Contextlib` to `contextlib.__all__` less the seven names left out: a name a later Python adds fails it until `Contextlib` answers it.
