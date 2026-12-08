# Design

The decision, its alternatives and its consequences are ADR 256
(`doc/adr/0256-xmlrpc-is-an-injected-class-holding-client-and-server.md`). This file keeps what is specific to the change.

## 1. `Xmlrpc` is built like `Http.client`

`poop/types/xmlrpc_.py` holds a `@final` class `Xmlrpc(Object, name="Xmlrpc")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's classes and
constants as attributes. `poop/transformers/xmlrpc_.py` holds
`NAMESPACE = {"Xmlrpc": Xmlrpc}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments, answers and failures

Each argument is guarded through the helpers in `poop/types/_network.py`, so
a wrong kind is refused naming the message, and each answer comes back as a
POOP value. `_network.answer` raises the module's own exceptions as their
mirrors, copied with their fields, and every other failure as
`Urllib.request` raises it.

`Xmlrpc` holds `client` and `server` as attributes, as `Http` holds its
modules (ADR 173). A `ServerProxy` and a `MultiCall` answer a message they do
not understand with a remote method of that name, through
`does_not_understand`. Values cross by a recursive converter that keeps
`DateTime` and `Binary` as POOP types. A server calls a program's block with
POOP values; a registered instance is dispatched to by a native object that
allows only the public methods the program's classes define.

## 3. `import xmlrpc`

`no_import`'s table of mirrored modules gains `xmlrpc`, with its sentence.
