# Design

The decision, its alternatives and its consequences are ADR 255
(`doc/adr/0255-socketserver-serves-through-a-program-s-handler-class.md`). This file keeps what is specific to the change.

## 1. `Socketserver` is built like `Http.client`

`poop/types/socketserver_.py` holds a `@final` class `Socketserver(Object, name="Socketserver")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's classes and
constants as attributes. `poop/transformers/socketserver_.py` holds
`NAMESPACE = {"Socketserver": Socketserver}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments, answers and failures

Each argument is guarded through the helpers in `poop/types/_network.py`, so
a wrong kind is refused naming the message, and each answer comes back as a
POOP value. `_network.answer` raises the module's own exceptions as their
mirrors, copied with their fields, and every other failure as
`Urllib.request` raises it.

The handler is bridged as `Http.server`'s is: a native subclass is built once
per program class, copies its settings, and sends `setup`, `handle` and
`finish` to an instance of the program's class made without a constructor.
A server reads its own settings off the program's subclass the same way, and
keeps itself on the native server so a handler's `server` answers it.
`socket` wraps the connection a handler is handed.

## 3. `import socketserver`

`no_import`'s table of mirrored modules gains `socketserver`, with its sentence.
