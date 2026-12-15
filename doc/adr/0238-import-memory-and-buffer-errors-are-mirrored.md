# 238. Import, memory and buffer errors are mirrored

Date: 2026-12-13

## Status

Accepted

Amends [34. Only the exceptions POOP can reach are mirrored](0034-only-the-exceptions-poop-can-reach-are-mirrored.md)

## Context

ADR 34 left `ImportError` out because a language with no `import` cannot reach it. It can: `Pickle.loads` raises `ModuleNotFoundError` for data that names a module that is not there. A program also reaches `MemoryError`, by asking for more memory than the machine has, and `BufferError`, by resizing an `Io.BytesIO` while `getbuffer` views it. None was mirrored, so a handler was given `Exception`, a kind the program never wrote, and `except_(MemoryError, …)` answered `NameError`.

## Decision

`ImportError`, `ModuleNotFoundError` and `ImportCycleError` under it, `MemoryError` and `BufferError` are mirrored, each under `Exception` where CPython's tree puts it. A caught or built `ImportError` answers `msg`, `name`, `path` and `name_from`, as Python's does.

## Consequences

- A handler is given the class that was raised, and a program names it in `except_`.
- `ImportCycleError` is mirrored with its parent though no POOP program imports anything, so the tree under `ImportError` is Python's whole.
- The import error `Pickle.loads` raises for a foreign module is read in another process, so its `name` is not carried back and answers `None`.
