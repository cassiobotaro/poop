# Design

The decision, its alternatives and its consequences are ADR 270
(`doc/adr/0270-keyword-is-an-injected-class-mirroring-the-keyword-module.md`). This file keeps what is specific to the change.

## 1. `Keyword` is built like `String`

`poop/types/keyword_.py` holds a `@final` class `Keyword(Object, name="Keyword")`
with `__slots__ = ()`, a `__new__` that refuses, `kwlist` and `softkwlist` as
class attributes and the module's functions as `@staticmethod`s.
`poop/transformers/keyword_.py` holds `NAMESPACE = {"Keyword": Keyword}`, added
to `_BINDING_SOURCES`, which also reserves the name against shadowing.

## 2. Arguments and answers

`iskeyword` and `issoftkeyword` guard their argument with `text_like`
(`poop/types/_argument.py`), narrowed to `str`, so a wrong kind is refused
naming the message. Each answers a POOP `bool` through `to_boolean`.

## 3. `import keyword`

`no_import`'s table of mirrored modules gains `keyword`, with its sentence.
