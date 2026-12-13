# 336. Os and Shutil take a bytes path

Date: 2026-12-13

## Status

Accepted

Amends [278. Os is an injected class mirroring files, directories and the environment](0278-os-is-an-injected-class-mirroring-files-directories-and-the-environment.md)

Amends [217. Shutil is an injected class mirroring the shutil module](0217-shutil-is-an-injected-class-mirroring-the-shutil-module.md)

## Context

Python's `os` and `os.path` take a `bytes` path wherever they take a `str` one, and answer in the kind they were given: `os.listdir(b".")` answers `bytes` names and `os.path.join(b"a", b"b")` answers `b'a/b'`. A program reads names that are not valid in the file system's encoding that way. `Os`'s functions that go through the bridge (ADR 331), as `Os.stat`, already took one, but `Os.path`, `Os.listdir`, `Os.mkdir`, `Os.remove` and the others ADR 278 wrote by hand answered `#listdir expects a str or a path, got a bytes`. `shutil`'s copies, `move`, `rmtree`, `chown`, `which` and `disk_usage` take one too, and `Shutil` refused it the same way.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

`Os.path`'s functions and the functions of `Os` that ADR 278 wrote take a `str`, a `bytes` or a `Path`, and answer a `bytes` for a `bytes` path, as Python's do. `Shutil`'s copies, `move`, `rmtree`, `chown`, `which` and `disk_usage` take a `bytes` path as well, and answer a `bytes` destination for one. Another kind is refused as `#listdir expects a str, a bytes or a path, got an int`. A `str` and a `bytes` in one call keep Python's sentence, `Can't mix strings and bytes in path components`.

`Path(b"/tmp")` stays refused, since Python's `pathlib` refuses it, and so do `Shutil.make_archive` and `unpack_archive`, which fail on a `bytes` path in Python.

## Consequences

A program carried over from Python that walks a directory in `bytes` runs in POOP. `Os.listdir` answers `str` or `bytes` names by what it was given, as Python's does.
