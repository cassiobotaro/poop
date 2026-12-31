# 363. A patch replaces a message of a mirrored module

Date: 2026-12-31

## Status

Accepted

Amends [254. Sys mirrors what a program reads of its run](0254-sys-mirrors-what-a-program-reads-of-its-run.md)

## Context

`Unittest.mock` (ADR 362) needs `patch`, which puts a mock where a program finds something and takes it out when the test ends. Most of what a test replaces is in a module: `Os.getcwd`, `Urllib.request.urlopen`, `Sys.argv`. POOP refuses to change a class it injects, `Os.getcwd = f`, so that every reader of `Os.getcwd()` knows what it does. Python lets a program write on a module and refuses to write on `int`.

`patch` is used as a context manager and as a decorator. POOP refuses both `with` and `@`. It also finds its target by importing what a text names, and a POOP program imports nothing.

## Decision

`patch`, `patch.object`, `patch.multiple`, `patch.dict` and `patch.stopall` are mirrored, with Python's arguments.

- A patch may replace a message or a value of a class POOP mirrors a module or a module's class as, and puts back what was there. Assigning one is refused as before. What Python refuses stays refused: `int`, `str` and the other builtins cannot be patched.
- `Sys.argv`, which a program cannot assign, may be patched with a list. So may the three streams.
- A name a class computes each time it is read, such as `Os.name`, has nothing to replace, and is refused: `Os computes #name — it cannot be patched`.
- A patch is put in place with `With(lambda: patch.object(...)).do(lambda mock: ...)`, or with `start` and `stop`. As a decorator is called, it is sent the test: `test_a = patch.object(Shop, "price")(test_a)`, or a class of tests, `T = patch.object(Shop, "price")(T)` (ADR 208).
- A text names what the program could name: `"__main__.fetch"` is a name of the program's, and `"os.getcwd"` or `"Os.getcwd"` a message of a module. It is looked up when the patch starts, as Python does, and never imported (ADR 360).

## Consequences

While a patch is in place every part of the program sees it, another thread included, as in Python. A POOP class that calls Python's function itself does not: patching `Random.random` leaves `Random.uniform` as it was.

A patch that is started and never stopped lasts until the program ends.
