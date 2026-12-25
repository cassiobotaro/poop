# 325. A mirrored module is loaded by the program that names it

Date: 2026-12-25

## Status

Accepted

Amends [62. Lazy imports break cycles; performance is guarded structurally](0062-lazy-imports-break-cycles-performance-is-guarded-structurally.md)

## Context

`poop -c None` took 0.48 s where `python -c None` takes 0.02 s. About 0.3 s of it was the hundred and more mirrored modules: `DEFAULT_NAMESPACE` held every one built, so every program imported all of them and the standard library's module under each, `sqlite3`, `email`, `multiprocessing` and `asyncio` among them, whatever it used.

ADR 62 allows a lazy import only where it breaks a cycle, and says no eager import becomes lazy.

A Python program pays for a module by importing it. A POOP program has no `import`; it names the module.

## Decision

The names a program writes are the imports of one module, `poop/transformers/_injected.py`, each a `lazy from … import …`. `DEFAULT_NAMESPACE` holds them unresolved. CPython resolves a lazy import it reads from any namespace, a program's included, so a name nobody loaded still answers.

The executor does not leave it to the first read. It loads every module the compiled program names before the program's first line, where a Python program's `import` lines run. Loading at the first send was rejected: the send may stand in an exit handler, where `concurrent.futures` refuses to be imported, deep in a recursion, or in the block `Timeit` times.

An exception crosses modules: `Gzip` raises `zlib.error` in a program that never names `Zlib`. `mirror_of` in `poop/types/exceptions.py` loads the module that mirrors a native it does not know, from a table by the native's module.

An import may also be lazy when the interpreter starts without needing it. Its comment starts with `# startup:`, as a cycle's starts with `# circular:`. `CancelledError`, which CPython defines in `asyncio`, is one, and so are the REPL and the error report in `poop/cli.py`.

What is loaded is asserted, and no timing is, as ADR 62 decided. `tests/test_startup.py` runs in processes of its own: a program that names no module loads none of the heavy ones, each injected name answers when it is the only one named, and the table of exceptions is complete.

## Consequences

`poop -c None` takes 0.22 s, and `import poop` 0.10 s. About half of what is left is `typer`, with the `pydantic` it loads, and `rich`.

A program pays for the modules it names, and for a module named in a branch it does not take, as in Python.

A module of `poop/types` that changes something outside itself when it is imported does so only for programs that load it. A module that depends on such a change imports the one that makes it, as `async_` imports `logging_`.

A name is injected by adding one import to `_injected.py`; the one-line modules that each held a `NAMESPACE` are gone. A standard library module missing from the Python build fails the program that names it, not every program.
