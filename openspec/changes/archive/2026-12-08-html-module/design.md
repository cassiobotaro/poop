# Design

The decision, its alternatives and its consequences are ADR 150
(`doc/adr/0150-html-is-an-injected-class-mirroring-the-html-module.md`).
This file keeps what is specific to the change.

## 1. `Html` is built like `Textwrap`

`poop/types/html_.py` holds a `@final` class `Html(Object, name="Html")` with
`__slots__ = ()`, a `__new__` that refuses, and its two functions as
`@staticmethod`s. `poop/transformers/html_.py` holds
`NAMESPACE = {"Html": Html}`, added to `_BINDING_SOURCES`, which also reserves
the name against shadowing.

## 2. Arguments

The text is read through `text_wrapper.a_str`, which refuses a non-`str` as
`#escape expects a str, got an int`. CPython's own refusal is an
`AttributeError` about `replace`, a message the program never sent. `quote`
must be a `bool` or a `Boolean`: `#escape's quote must be a bool, got an int`.

## 3. `import html`

`no_import`'s table of mirrored modules gains `html` and its sentence; the
table already matches a submodule (`html.parser`) by its first part.
