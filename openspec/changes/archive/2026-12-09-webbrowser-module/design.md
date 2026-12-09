# Design

The decision, its alternatives and its consequences are ADR 286
(`doc/adr/0286-webbrowser-is-an-injected-class-mirroring-the-webbrowser-module.md`). This file keeps what is specific to the change.

## 1. `Webbrowser` is built like `Netrc`

`poop/types/webbrowser_.py` holds a `@final` class `Webbrowser(Object,
name="Webbrowser")` with `__slots__ = ()`, a `__new__` that refuses, the
module's functions as `@staticmethod`s and `Error`, a `module_mirror` of
`webbrowser.Error`, as a class attribute.

## 2. `BaseBrowser`

A `@final` POOP type holding the native controller in `_native`, built by
`_of`, with a `__new__` that refuses. Its messages guard their arguments and
call the native controller's.

## 3. Tests

No test reaches a real browser: a fixture replaces `webbrowser`'s table of
browsers with one that records what it is asked to open.
