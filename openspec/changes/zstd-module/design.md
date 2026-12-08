# Design

The decision, its alternatives and its consequences are ADR 262
(`doc/adr/0262-zstd-is-an-injected-class-mirroring-the-compression-zstd-module.md`). This file keeps what is specific to the change.

## 1. `Zstd` is built like `Lzma`

`poop/types/zstd_.py` holds a `@final` class `Zstd(Object, name="Zstd")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's functions as
`@staticmethod`s. `poop/transformers/zstd_.py` holds
`NAMESPACE = {"Zstd": Zstd}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments and answers

Each argument is guarded through the helpers in `poop/types/_argument.py`, so
a wrong kind is refused naming the message, and each answer comes back as a
POOP value. A failure the module raises keeps its own sentence when it names
no construct POOP forbids (ADR 38); only its class becomes the mirror
`except_` catches. `set_pledged_input_size`'s own sentence names the message
as a call, so POOP words it.

The three enums are POOP `IntEnum`s whose values are read off the natives. A
parameter key in `options` is handed to zstd as the native member, so zstd
still tells a compression parameter from a decompression one.

## 3. `import compression.zstd`

`no_import`'s table of mirrored modules gains `compression.zstd`. `_mirror`
looks up the longest dotted prefix, where it looked up the first segment, so
`compression.gzip` keeps the general sentence; a `from` import also looks up
`module.name`, so `from compression import zstd` is named.
