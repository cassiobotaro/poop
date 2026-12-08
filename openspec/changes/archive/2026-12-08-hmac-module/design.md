# Design

The decision, its alternatives and its consequences are ADR 260
(`doc/adr/0260-hmac-is-an-injected-class-mirroring-the-hmac-module.md`). This
file keeps what is specific to the change.

## 1. `Hmac` is built like `Hashlib`

`poop/types/hmac_.py` holds a `@final` class `Hmac(Object, name="Hmac")`
with `__slots__ = ()`, a `__new__` that refuses, its functions as static
messages and its constants as attributes. `poop/transformers/hmac_.py` holds
`NAMESPACE = {"Hmac": Hmac}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments, answers and failures

`Hashlib`'s helpers `_answer`, `_data` and `_kind` are reused: a refusal of
`hmac`'s is raised as its mirror with `hmac`'s sentence, and a wrong kind of
data is refused naming the message. The key is guarded on its own, since
`hmac` takes a `bytes` or a `bytearray` and refuses a `memoryview`.

`digestmod` is turned into the name `hashlib.new` takes. A `str` is that
name. `Hashlib.sha256` reaches the message as a block over the function
`Hashlib` holds, so the function `_fn` wraps is looked up in a table of
`Hashlib`'s twelve constructors; `Hashlib.blake2b` and `Hashlib.blake2s` are
classes and are looked up as they are. Anything else is refused.

## 3. `import hmac`

`no_import`'s table of mirrored modules gains `hmac`, with its sentence.
