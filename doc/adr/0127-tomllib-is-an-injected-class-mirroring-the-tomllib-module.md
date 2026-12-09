# 127. Tomllib is an injected class mirroring the tomllib module

Date: 2026-12-08

## Status

Accepted

Amended by [289. A refusal spells none, a file opened as text or bytes, and a list of strs](0289-a-refusal-spells-none-a-file-opened-as-text-or-bytes-and-a-list-of-strs.md)

## Context

ADR 100 made `Json` an injected class mirroring Python's `json` module, and ADR 111 gave POOP file I/O through `Path`, whose `open` answers a `File`. A POOP program that reads its settings from a `pyproject.toml` or an `app.toml` has no way to parse them, and `import tomllib` is refused (ADR 9).

The project owner asked for `tomllib` under the rules set for `Math`: the module is a class, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `str` and file objects have no TOML method, so the functions live on `Tomllib` alone.

`tomllib.__all__` holds `loads`, `load` and `TOMLDecodeError`. TOML has dates, times and date-times, which `tomllib` answers as `datetime` objects; ADR 101 gave POOP `Date`, `Time` and `DateTime`.

## Decision

`Tomllib` is injected into every program beside the other injected classes. It has no instances.

- `loads(s, /, *, parse_float)` takes a `str`. `load(fp, /, *, parse_float)` takes a `File` opened in binary mode, as `tomllib.load` does; a text `File` is refused in POOP's words, naming `Path("config.toml").open("rb")`, where CPython's sentence names `open`, a builtin POOP bans.
- Both answer a `dict` built by POOP's bridge: a table is a `dict`, an array a `list`, a string a `str`, an integer an `int`, a float a `float`, a boolean a `bool`, and a date, a time or a date-time a `Date`, a `Time` or a `DateTime`.
- `parse_float` is a block. It receives each float's text as a `str`, and what it answers is the value, as in Python: `parse_float=lambda t: Decimal(t)`.
- `TOMLDecodeError` is an attribute: the mirror of `tomllib.TOMLDecodeError`, under the `ValueError` mirror, as in Python. It keeps `tomllib`'s sentence, which names the line and column.

## Consequences

- `import tomllib` is answered with `import is forbidden — tomllib is already in scope as Tomllib, as in Tomllib.loads('a = 1')`. The general sentence lists `Tomllib` among the injected names.
- A program's own class named `Tomllib` is refused as a shadow of an injected name.
- POOP reads TOML but cannot write it, as Python's standard library cannot.
- `tests/test_types/test_tomllib.py` holds `Tomllib` to `tomllib.__all__`: a name a later Python adds fails it until `Tomllib` answers it.
