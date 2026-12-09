# Design

The decision, its alternatives and its consequences are ADR 274
(`doc/adr/0274-warnings-is-an-injected-class-mirroring-the-warnings-module.md`). This file keeps what is specific to the change.

## 1. The `Warning` tree is twelve more builtin mirrors

`exceptions.py`'s `_HIERARCHY` gains `Warning` under `Exception` and its eleven
subclasses under `Warning`; `mirrors.py` binds each under its name. Being in
`MIRRORS`, they are rewritten by `ExceptionTransformer` and reserved against
shadowing as the other mirrors are.

## 2. `Warnings` is built like `Contextlib`

`poop/types/warnings_.py` holds a `@final` class `Warnings(Object,
name="Warnings")` with `__slots__ = ()`, a `__new__` that refuses, the
functions as `@staticmethod`s and `catch_warnings` as an attribute.
`poop/transformers/warnings_.py` holds `NAMESPACE = {"Warnings": Warnings}`,
added to `_BINDING_SOURCES`.

## 3. `warn` finds the program's frame itself

`warn` walks the stack from its caller, counting only frames outside the
`poop` package and stopping at `poop/executor.py`, and hands the frame's file,
line and `__warningregistry__` to `warnings.warn_explicit` with the module
`__main__`. Past the program it names `<sys>`, line 0, module `sys`.

## 4. A filter on a mirror is a filter on its native

`filterwarnings`, `simplefilter` and `catch_warnings` pass the native class
behind a mirror, so a filter matches Python's own warnings as well as the
mirror, a subclass of the native. `warn` keeps the mirror, so a warning a
filter turns into an error is raised as the mirror.

## 5. `catch_warnings(record=True)` records through `showwarning`

On entry the native `catch_warnings` (without `record`) saves the filters and
`showwarning`; `showwarning` is then replaced by a hook that appends a
`WarningMessage` to the `List` the body is handed. The native's exit puts both
back.

## 6. `import warnings`

`no_import`'s table of mirrored modules gains `warnings`, with its sentence.
