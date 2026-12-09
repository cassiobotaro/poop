# Design

The decision, its alternatives and its consequences are ADR 278
(`doc/adr/0278-os-is-an-injected-class-mirroring-files-directories-and-the-environment.md`).
This file keeps what is specific to the change.

## 1. `Os` is built like `Platform`

`poop/types/os_.py` holds a `@final` class `Os(Object, name="Os")` with
`__slots__ = ()`, a `__new__` that refuses, the five functions as
`@staticmethod`s, and `environ` and `path` as class attributes.
`poop/transformers/os_.py` holds `NAMESPACE = {"Os": Os}`, added to
`_BINDING_SOURCES`.

## 2. Paths and failures

Every path goes through `Path`'s `a_segment`, so a `str` or a `Path` is taken
and anything else refused naming the message. Every call that reaches the disk
goes through `Path`'s `answer`, so an `OSError` is its mirror, worded as the
disk words it.

## 3. `Os.environ`

One `Environ` object, named `Os.environ`, over `os.environ`, with `Shelf`'s
messages (`at`, `at_put`, `includes`, `get`, `setdefault`, `pop`, `keys`,
`values`, `items`, `len`) and `copy`, which answers a `Dict`. A missing key is
`no_key`'s `KeyError`.

## 4. `Os.path`

A class named `Os.path`, as `Urllib.parse` is, whose functions call `os.path`
and answer `Str`, `Tuple`, `Boolean` or numbers, and whose constants are
POOP values.

## 5. Holding the classes to the modules

The test asserts `Os`'s messages are the seven names ADR 278 keeps, and
`Os.path`'s are `posixpath.__all__` minus the five it leaves out. The wording
sweep leaves the three classes unsampled: its `"zz"` would be written into the
process's environment.
