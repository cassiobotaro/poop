# Design

The decision, its alternatives and its consequences are ADR 104
(`doc/adr/0104-textwrap-is-an-injected-class-mirroring-the-textwrap-module.md`).
This file keeps what is specific to the change.

## 1. `Textwrap` is built like `Statistics`

`poop/types/textwrap_.py` holds a `@final` class
`Textwrap(Object, name="Textwrap")` with `__slots__ = ()`, a `__new__` that
refuses, `TextWrapper` as an attribute and its functions as `@staticmethod`s.
`poop/transformers/textwrap_.py` holds `NAMESPACE = {"Textwrap": Textwrap}`,
added to `_BINDING_SOURCES`, which also reserves the name against shadowing.

## 2. Settings

`poop/types/text_wrapper.py` keeps Python's twelve keyword defaults in one
table, `_DEFAULTS`. One helper, `options`, turns the settings a program wrote
into natives: `initial_indent`, `subsequent_indent` and `placeholder` through
`a_text`, `width`, `tabsize` and `max_lines` through `an_int`, the rest by
truthiness, as Python reads them. An absent setting (`None` or `none`) is left
out, so `textwrap` applies its own default. A name outside the table is
refused as `#fill has no setting named tab_size`, where CPython would answer
`TextWrapper.__init__() got an unexpected keyword argument`. `wrap`, `fill`
and `shorten` take `**settings`, as Python's take `**kwargs`; `shorten`
refuses `max_lines`, which Python's sets itself.

## 3. Answers and refusals

The text is guarded as a `str` (`#wrap expects a str, got an int`). `wrap`
answers a `List` of `Str`, the others a `Str`. `answer` calls the native and
raises a `ValueError` as its mirror with the same sentence. `indent`'s
predicate is guarded by `a_block` and called with a `Str`; its answer is read
by truthiness.

## 4. `TextWrapper`

Wraps a native `textwrap.TextWrapper` built from the guarded settings. `wrap`
and `fill` are messages; each setting is a message answering a POOP value.
`__slots__` holds only the native, so `w.width = 40` is refused as
`range(3).start = 1` is. It prints as `TextWrapper(width=70)`, with every
setting that differs from Python's default.

## 5. `import textwrap`

`no_import`'s table of mirrored modules gains `textwrap` and its sentence.
