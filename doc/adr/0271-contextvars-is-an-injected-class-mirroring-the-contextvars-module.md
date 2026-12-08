# 271. Contextvars is an injected class mirroring the contextvars module

Date: 2026-12-08

## Status

Accepted

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. `import contextvars` is refused (ADR 9). A POOP program that runs tasks through `Async` (ADR 140) has no way to keep a value per task, such as the user a request belongs to, except passing it down every call.

`contextvars.__all__` holds `ContextVar`, `Token`, `Context` and `copy_context`. A `ContextVar` holds a value per context: `get` reads it, `set` answers a `Token`, and `reset(token)` puts back the value the token replaced. Since Python 3.14, a `Token` is also a context manager that resets its variable on exit. A `Context` is a read-only mapping from each variable to its value, and `run(callable, *args)` calls the callable inside it. `asyncio` runs each task in a copy of the context it was created in.

A program's context is not only its own: the modules behind POOP's types (`decimal`, `asyncio`) keep context variables of their own, which a program never built and cannot name.

## Decision

`Contextvars` is injected into every program beside the other injected classes. It has no instances.

- `Contextvars.ContextVar(name, default=...)` builds a variable. `name` is an attribute; `get(default)`, `set(value)` and `reset(token)` are messages under Python's names. A variable with no value and no default is refused as a `LookupError` that names it.
- `set` answers a `Token`, with `var` and `old_value` as attributes, and `Contextvars.Token.MISSING` as the `old_value` of a variable that had no value. A token has no constructor. `With` enters a token and resets its variable when the body ends, as Python's `with var.set(value):` does.
- `Contextvars.copy_context()` answers a `Context`, and `Contextvars.Context()` an empty one. `run(block, *args)` sends the block in it and answers what the block answers. A context is read with `Dict`'s spelling: `at`, `get`, `includes`, `keys`, `values`, `items`, `len` and `iter`; `keys`, `values` and `items` answer lists. `copy` answers a copy.
- A context lists only the variables the program built. The others still travel with it, so `run` behaves as in Python.
- Each POOP type wraps the native object, so `Async` runs each task in a copy of the context it was started from, with no change to `Async`.
- CPython's refusals name a token or a variable by a `repr` that carries an address (`<Token used var=<ContextVar name='x' at 0x…> at 0x…> has already been used once`). They are worded as POOP's (ADR 38), without the address: `#reset was already sent this token of <ContextVar name='x'>`.

`Async.create_task`'s `context` keyword stays out: `Async` is ADR 140's, and a task already copies the context it is started from.

## Consequences

- `import contextvars` is answered with `import is forbidden — contextvars is already in scope as Contextvars, as in Contextvars.ContextVar("user")`. The general sentence lists `Contextvars`.
- A program's own class named `Contextvars` is refused as a shadow of an injected name.
- A variable built inside a block, rather than once at the top of a program, is never freed, as in Python, where a context holds its variables strongly.
- `tests/test_types/test_contextvars.py` holds `Contextvars` to `contextvars.__all__`: a name a later Python adds fails it until `Contextvars` answers it.
