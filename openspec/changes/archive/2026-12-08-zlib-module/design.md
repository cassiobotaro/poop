# Design

The decision, its alternatives and its consequences are ADR 125
(`doc/adr/0125-zlib-is-an-injected-class-mirroring-the-zlib-module.md`).
This file keeps what is specific to the change.

## 1. `Zlib` is built like `Math`

`poop/types/zlib_.py` holds a `@final` class `Zlib(Object, name="Zlib")` with
`__slots__ = ()`, a `__new__` that refuses, its constants as class attributes
wrapped as `Int` or `Str`, and its functions as `@staticmethod`s.
`poop/transformers/zlib_.py` holds `NAMESPACE = {"Zlib": Zlib}`, added to
`_BINDING_SOURCES`, which also reserves the name against shadowing.

## 2. The stream objects

`Compress` and `Decompress` are `@final` POOP types that hold the native
object `zlib` answered. They are built through a private `_of` classmethod;
their `__new__` refuses and names the `Zlib` message that answers one. `copy`
answers a new wrapper around the native copy. `Decompress`'s `eof`,
`unused_data` and `unconsumed_tail` are `@property`s, so they read as
attributes and refuse an assignment.

## 3. Arguments and failures

Data goes through `bytes_like`, integers through `an_int`. `zdict` is left
out of the native call when absent, so `compressobj` and `decompressobj` keep
`zlib`'s own defaults. Every native call goes through `answer`, which raises
`zlib.error` as `Zlib.error`, and `ValueError` and `OverflowError` as their
mirrors, each with `zlib`'s sentence.

`Zlib.error` is built with `PoopExcMeta` under the `Exception` mirror and
registered in `NATIVE_TO_POOP`, as `Statistics.StatisticsError` is.

## 4. `import zlib`

`no_import`'s table of mirrored modules gains `zlib`, with its sentence.
