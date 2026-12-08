# Design

The decision, its alternatives and its consequences are ADR 239
(`doc/adr/0239-pickle-is-an-injected-class-mirroring-part-of-the-pickle-module.md`). This file keeps what is specific to the change.

## 1. `Pickle` is built like `Math`

`poop/types/pickle_.py` holds a `@final` class `Pickle(Object, name="Pickle")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's functions as
`@staticmethod`s. `poop/transformers/pickle_.py` holds
`NAMESPACE = {"Pickle": Pickle}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments and answers

Each argument is guarded through the helpers in `poop/types/_argument.py`, so
a wrong kind is refused naming the message, and each answer comes back as a
POOP value. A failure the module raises keeps its own sentence when it names
no construct POOP forbids (ADR 38); only its class becomes the mirror
`except_` catches.

## 2a. The restriction

`dumps` walks the value with a memo, as `deepcopy` does, and turns each POOP
value into its native twin; an instance of a program class becomes an object
that `pickle` writes as `copyreg.__newobj__` over the class and a state
`dict`. A program class is written by `persistent_id` as `class:` and its
name. `loads` reads with an `Unpickler` whose `find_class` answers only a
listed set of natives and whose `persistent_load` finds the class by name in
the globals of the running program, found on the stack. What it read is walked
back into POOP values, the instances' attributes included.

## 3. `import pickle`

`no_import`'s table of mirrored modules gains `pickle`, with its sentence.
