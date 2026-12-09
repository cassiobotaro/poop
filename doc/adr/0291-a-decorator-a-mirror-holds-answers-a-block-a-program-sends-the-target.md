# 291. A decorator a mirror holds answers a block a program sends the target

Date: 2026-12-09

## Status

Accepted

Amends [233. Reprlib is an injected class mirroring part of the reprlib module](0233-reprlib-is-an-injected-class-mirroring-part-of-the-reprlib-module.md)

Amends [274. Warnings is an injected class mirroring the warnings module](0274-warnings-is-an-injected-class-mirroring-the-warnings-module.md)

Amends [279. Unittest runs a program's test cases](0279-unittest-runs-a-program-s-test-cases.md)

## Context

POOP takes `@` only for `property`, `classmethod`, `staticmethod` and `dataclass` (ADR 130). A mirrored module's decorator was handled two ways:

- `Functools.cache`, `Functools.lru_cache` (ADR 129) and `Atexit.register` (ADR 285) are sent the block, and answer what Python's decorator would bind: `fib = Functools.cache(lambda n: ...)`.
- `unittest.skip`, `skipIf`, `skipUnless` and `expectedFailure` (ADR 279), `reprlib.recursive_repr` (ADR 233) and `warnings.deprecated` (ADR 274) were left out as decorators.

Both kinds are the same call in Python: `@deco` over `def f` is `f = deco(f)`. The first way keeps them; the second loses them.

## Decision

Every decorator a mirrored module holds is a message of its class, sent the way Python calls it. A decorator with arguments answers a block that a program sends the target; the target is a block or a method, and what comes back is bound where the program writes it, in a class body as a method:

- `Unittest.skip(reason)`, `Unittest.skipIf(condition, reason)` and `Unittest.skipUnless(condition, reason)` answer a block. Sent a test, it answers the test marked skipped; sent a `TestCase` class, it answers the class, every test of it skipped. `Unittest.expectedFailure(test)` answers the test marked. The runner reports each as Python's does: `skipped 'reason'`, `expected failure`, `unexpected success`.
- `Reprlib.recursive_repr(fillvalue="...")` answers a block. Sent a method, it answers a block that answers `fillvalue` when the method is called again on the same object while it runs. A program writes it under a name of its own and sends it from `repr`, since the `no_repr` validator refuses the name `repr` anywhere but a `def`.
- `Warnings.deprecated(message, /, *, category=DeprecationWarning, stacklevel=1)` answers a block. Sent a block or a method, it answers a block that warns at the caller's line before it runs the target; `category=None` warns nothing. A class is refused: Python's form wraps its construction, which POOP builds itself.

A wrong kind is refused in POOP's words (ADR 38).

## Consequences

- ADRs 233, 274 and 279 keep their decisions but not their exclusions of these names; `tests/test_types/test_unittest.py`, `test_reprlib.py` and `test_warnings.py` hold the classes to them.
- `contextmanager`, `asynccontextmanager` and `ContextDecorator` stay out (ADR 221): they need `yield`, not a decorator.
- A later mirror's decorator follows this decision rather than leaving the name out.
