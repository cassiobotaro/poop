# 234. Plistlib is an injected class mirroring the plistlib module

Date: 2026-12-08

## Status

Accepted

## Context

A POOP program that reads or writes a property list, the settings format of macOS and iOS, has no spelling for it, and `import plistlib` is refused (ADR 9).

The project owner asked for `plistlib` under the rules set for `Math` (ADR 94). `plistlib.__all__` holds `load`, `loads`, `dump` and `dumps`, the class `UID`, the formats `FMT_XML` and `FMT_BINARY`, members of an `Enum`, and `InvalidFileException`, a `ValueError`. A property list holds dicts, arrays, strings, integers, floats, booleans, bytes, datetimes and, in the binary format, UIDs.

## Decision

`Plistlib` is injected into every program beside the other injected classes. It has no instances. It is built as `Json` is (ADR 100): a property list crosses as POOP's own values.

- `loads(value, *, fmt, aware_datetime)` takes a `bytes` or a `str`, and `load(fp, ...)` a `File` opened as bytes. They answer a `Dict`, a `list`, a `str`, an `int`, a `float`, a `bool`, a `bytes`, a `DateTime` or a `UID`, nested as the list nests them.
- `dumps(value, *, fmt, sort_keys, skipkeys, aware_datetime)` answers a `bytes`, and `dump(value, fp, ...)` writes to a `File` opened as bytes. A `tuple` is written as an array, as in Python.
- `FMT_XML` and `FMT_BINARY` are the two values of a POOP type, `PlistFormat`, that prints as Python's members print and answers `value`. `fmt` takes one of them.
- `UID(data)` is a POOP type with Python's `data` attribute, equal to and hashed as another of the same `data`.
- `InvalidFileException` is mirrored under `ValueError`.

Left out: `dict_type`, which takes a Python class.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `Plistlib.load(5)` answers `#load's fp must be a file opened as bytes, got an int`. `plistlib`'s own sentences pass through: `Invalid file`, `keys must be strings`. `unsupported type: <class 'set'>` names the native class as Python prints it, and is answered as `unsupported type: set`.

## Consequences

- `import plistlib` is answered with `import is forbidden — plistlib is already in scope as Plistlib, as in Plistlib.loads(data)`. The general sentence lists `Plistlib` among the injected names.
- A program's own class named `Plistlib` is refused as a shadow of an injected name.
- A `PlistFormat` is not an `Enum` a program can walk; it has the two values `Plistlib` holds.
- `tests/test_types/test_plistlib.py` holds `Plistlib` to `plistlib.__all__`: a name a later Python adds fails it until `Plistlib` answers it.
