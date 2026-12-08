# Design

The decision, its alternatives and its consequences are ADR 230
(`doc/adr/0230-io-is-an-injected-class-mirroring-part-of-the-io-module.md`). This file keeps what is specific to the change.

## 1. `Io` is built like `Math`

`poop/types/io_.py` holds a `@final` class `Io(Object, name="Io")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's functions as
`@staticmethod`s. `poop/transformers/io_.py` holds
`NAMESPACE = {"Io": Io}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments and answers

Each argument is guarded through the helpers in `poop/types/_argument.py`, so
a wrong kind is refused naming the message, and each answer comes back as a
POOP value. A failure the module raises keeps its own sentence when it names
no construct POOP forbids (ADR 38); only its class becomes the mirror
`except_` catches.

`StringIO` and `BytesIO` extend `File`, which stops being final; each builds
its native stream in `__new__` and adds `getvalue` and the rest of what
Python's adds. `TextIOWrapper` answers a `File` opened as text.

## 3. `import io`

`no_import`'s table of mirrored modules gains `io`, with its sentence.
