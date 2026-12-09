# Design

The decision, its alternatives and its consequences are ADR 281
(`doc/adr/0281-stringprep-is-an-injected-class-mirroring-the-stringprep-module.md`). This file keeps what is specific to the change.

## 1. `Stringprep` is built like `Keyword`

`poop/types/stringprep_.py` holds a `@final` class `Stringprep(Object,
name="Stringprep")` with `__slots__ = ()` and a `__new__` that refuses. Each
lookup is a `staticmethod` made by `_in_table` or `_map_table` from the
native function's name, so the eighteen share one guard and one conversion.
`poop/transformers/stringprep_.py` holds `NAMESPACE = {"Stringprep":
Stringprep}`, added to `_BINDING_SOURCES`.

## 2. Arguments and answers

The character is guarded by `Unicodedata`'s `_char`, which refuses a value
that is not a `str` and a `str` that is not one character long, naming the
message. An `in_table_*` answers through `to_boolean`, a `map_table_*` a `Str`.
