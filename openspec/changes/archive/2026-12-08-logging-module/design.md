# Design

The decision, its alternatives and its consequences are ADR 181
(`doc/adr/0181-logging-is-an-injected-class-mirroring-the-logging-module.md`).
This file keeps what is specific to the change.

## 1. Wrappers over `logging`'s own objects

Every POOP `Logger`, `Handler`, `Formatter` and `Filter` holds the native
object in `_native`. A weak map from native to POOP object (`_twin`) answers
the same POOP object for a native one every time, and wraps a native one the
program never built (the root logger, a handler `basicConfig` added).

## 2. Shims for a program's overrides

A POOP handler's native object is a subclass of the matching `logging` class
(`_HandlerShim`, `_StreamHandlerShim`, `_FileHandlerShim`, `_NullHandlerShim`),
and so are a formatter's and a filter's. Each shim method checks, through the
classes' dicts, whether the program's subclass defines the method; if it does,
the shim wraps the record as a `LogRecord` and sends it the message, and
otherwise runs `logging`'s own. The POOP class's own method calls `logging`'s
base implementation directly, so `super().format(record)` in an override does
not come back to the override.

## 3. The caller and the traceback

`Logger._send` does `_log`'s three steps itself: `findCaller` with a
`stacklevel` counted past every frame in the `poop` package and the standard
library, `makeRecord`, and `handle`. A function named `<lambda>` is renamed
`<block>`. When there is an exception, `exc_text` is filled before any
formatter sees the record, with the program's frames only and the failure
through `poop_message`.

## 4. Arguments

Message arguments cross with `to_python`, so `%d` and `%(key)s` format POOP
values. A level is an `int` or a level name; a stream is a `File` or absent; a
file name is a `str` or a `Path`. `basicConfig`'s keywords go through one table
of converters.

## 5. `import logging`

`no_import`'s table of mirrored modules gains `logging`, which also covers
`import logging.handlers`.
