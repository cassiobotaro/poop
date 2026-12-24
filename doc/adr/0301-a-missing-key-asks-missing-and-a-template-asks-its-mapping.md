# 301. A missing key asks __missing__, and a template asks its mapping

Date: 2026-12-24

## Status

Accepted

Amends [113. Collections is injected as the names a program imports from it](0113-collections-is-injected-as-the-names-a-program-imports-from-it.md)

Amends [262. Printf-style formatting and format fields run as in Python](0262-printf-style-formatting-and-format-fields-run-as-in-python.md)

## Context

Python's `d[k]` sends `__missing__` when a subclass of `dict` lacks the key. `at` never did, for a subclass of `dict`, `frozendict`, `OrderedDict`, `Counter`, `defaultdict` or `ChainMap`, so the method a program wrote was not called. A `ChainMap` over such a mapping did not ask it either.

`%`, `format_map`, `String.Template.substitute`, `String.Formatter` and `translate` crossed the whole mapping to a native `dict` before they read it. A `defaultdict` then raised `KeyError` for a name it would have made, a `ChainMap` was refused by `%`, `Counter` had no zero, and `Os.environ` or a program's object with `__getitem__` was refused, all of which Python takes.

## Decision

- `at` answers a missing key with `__missing__`: a subclass's own, the factory for a `defaultdict`, zero for a `Counter`, and a `KeyError` for the rest. A `ChainMap` asks each mapping by its own reading first, as Python's does.
- The template messages hand Python a lookup that asks the program's mapping for each key when a field needs it. Anything that answers `at` by key serves; a sequence is still refused by `format_map`.
- `get` and `includes` never ask `__missing__`, as in Python.

## Consequences

- `defaultdict(lambda: "?")` fills every field of a template, and stores what it made.
- A class with `__getitem__` fills a template and is handed the key as a POOP `str`.
