# 352. Selectors mirrors Python's selectors module

Date: 2026-12-29

## Status

Accepted

## Context

`Select` (ADR 256) answers which descriptors are ready, and leaves the program to keep what each one is for. Python's `selectors` keeps it, a key for each file with the data the program attached, and picks the best call the system has. It is what Python's documentation recommends over `select`. ADR 286 closed the list of mirrored modules, and a new one enters only when the project owner asks for it. The project owner asked for `selectors`.

## Decision

`Selectors` is an injected class mirroring `selectors`, and `import selectors` is refused in favour of it.

- Each selector is a POOP class over Python's of the same name, and `DefaultSelector` is the one Python picks. The classes are the ones the running system has, `KqueueSelector` and `DevpollSelector` included, since they differ only in the native object they hold. The project's CI runs on Linux and tests the ones Linux has.
- Python's selector is handed the program's objects as they are, so `key.fileobj` and `key.data` are the very objects registered. Only the reading of a descriptor is POOP's: an `int`, a `File`, a `socket` or any object that answers `fileno`. It replaces `_fileobj_lookup`, a private method of Python's class, because the alternative, a stand-in object around each file, loses the identity Python looks a closed file up by.
- `SelectorKey` is a named tuple, and `get_map` answers a live, read-only mapping, read with `at` and `get`.
- `BaseSelector` extends `Abc.ABC`. A program's own selector extends it and has Python's `modify`, `get_key` and `close`.
- What a program's subclass overrides, `register` and `unregister` in `modify`, `get_map` in `get_key` and `close` at the end of `With`, is what is sent (ADR 334).

## Consequences

The event loop of Python's documentation, whose `data` is the block to call, carries over to POOP as it is.

A change to `_fileobj_lookup` in a later Python shows in `tests/test_python_parity.py`, which registers a `socket` in every selector Linux has.

Two answers for one file are equal keys and not the same object, where Python answers one object.
