# Design

The decision, its alternatives and its consequences are ADR 102
(`doc/adr/0102-string-is-an-injected-class-mirroring-the-string-module.md`).
This file keeps what is specific to the change.

## 1. `String` is built like `Math`

`poop/types/string_.py` holds a `@final` class `String(Object, name="String")`
with `__slots__ = ()`, a `__new__` that refuses, the nine constants as `Str`
class attributes, `capwords` as a `@staticmethod`, and `Formatter` and
`Template` as class attributes. `poop/transformers/string_.py` holds
`NAMESPACE = {"String": String}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing. The file names take the trailing
underscore because `poop/types/string.py` and `poop/transformers/string.py`
already hold `Str`.

## 2. `Template`

`poop/types/template.py` wraps a native `string.Template`. The POOP class
holds the five class attributes as POOP values and `_native`, the native class
that does the work. `__init_subclass__` reads the subclass's attributes,
checks their kinds (`Bad.delimiter expects a str, got an int`), and builds a
native subclass; `pattern` is handed over only when the subclass's own body
wrote one, the test CPython makes. The native pattern is read at once, so a
bad pattern is refused where the class is written, and the subclass's
`pattern` becomes a `Re.Pattern` over the compiled native (ADR 99). A body may
write `pattern` as a `str` or a `Pattern`.

`substitute` and `safe_substitute` take an optional mapping and keywords,
crossed with `a_mapping` and `to_python`; the keywords win. CPython's bare
`KeyError('what')` is reworded with `str.format`'s sentence; `Invalid
placeholder in string: line 1, col 5` passes through.

## 3. `Formatter`

`poop/types/formatter.py` holds `Formatter` and `_Engine`, a native
`string.Formatter` subclass whose `parse`, `get_field`, `check_unused_args`,
`convert_field` and `format_field` send the matching message to the POOP
receiver and cross the answer back. `vformat` runs `_Engine(self).vformat`.
The POOP defaults implement each hook in POOP terms:

- `get_field` refuses a field holding `.` or `[` with the sentence
  `str.format` answers (`_field_access_refusal`, extracted from
  `poop/types/string.py`), then answers `(get_value(key, …), key)`.
- `get_value` indexes the arguments itself, raising `str.format`'s
  `IndexError` and `KeyError` sentences.
- `format_field` and `convert_field` work on `to_python(value)`, as
  `str.format` does. An unknown conversion is refused in POOP's words, since
  CPython's sentence calls it a "specifier".

Failures out of the engine go through `_template_refusal`, as `str.format`'s
do, and a refusal POOP already raised passes through it untouched.

## 4. `import string`

`string` joins `no_import`'s table of mirrored modules with its own sentence.
