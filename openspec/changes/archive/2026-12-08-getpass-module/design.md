# Design

The decision, its alternatives and its consequences are ADR 272
(`doc/adr/0272-getpass-is-an-injected-class-mirroring-the-getpass-module.md`). This file keeps what is specific to the change.

## 1. `Getpass` is built like `Quopri`

`poop/types/getpass_.py` holds a `@final` class `Getpass(Object, name="Getpass")`
with `__slots__ = ()`, a `__new__` that refuses, the module's functions as
`@staticmethod`s and `GetPassWarning` as an attribute.
`poop/transformers/getpass_.py` holds `NAMESPACE = {"Getpass": Getpass}`, added
to `_BINDING_SOURCES`, which also reserves the name against shadowing.

## 2. Arguments, answers and failures

Each argument is guarded in the module, so a wrong kind is refused naming the
message and the argument. `path_.answer` raises an `OSError` or a `ValueError`
as its mirror; an `EOFError` is raised with `Str.input`'s sentence.
`GetPassWarning` is a `module_mirror` under `Exception`, and is filtered out
around the call to `getpass.getpass`.

## 3. `import getpass`

`no_import`'s table of mirrored modules gains `getpass`, with its sentence.
