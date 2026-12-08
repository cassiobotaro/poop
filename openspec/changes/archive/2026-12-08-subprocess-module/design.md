# Design

The decision, its alternatives and its consequences are ADR 277
(`doc/adr/0277-subprocess-runs-other-programs-from-a-list-of-words.md`). This
file keeps what is specific to the change.

## 1. `Subprocess` is built like `Platform`

`poop/types/subprocess_.py` holds a `@final` class
`Subprocess(Object, name="Subprocess")` with `__slots__ = ()`, a `__new__` that
refuses, `run` and `check_output` as `@staticmethod`s, and `CompletedProcess`
and the three exceptions as class attributes. `poop/transformers/subprocess_.py`
holds `NAMESPACE = {"Subprocess": Subprocess}`, added to `_BINDING_SOURCES`.

## 2. Arguments

Every argument is guarded before `subprocess.run` sees it, so a wrong kind is
refused naming the message: `args` is a `List` or `Tuple` of `Str`s or paths;
`shell` must be false; `input` is `bytes`, or a `str` when `text` is true;
`timeout` is a number; `cwd` a `str` or a path; `env` a dict of `str`s.

## 3. Failures

`subprocess`'s exceptions are mirrored with `module_mirror`, their fields read
through properties as `_network.field` does, and copied with `_network.copied`.
Their `__str__` is CPython's, read off a native copy. An `OSError`, such as a
missing program, goes through `Path`'s `answer`.

## 4. Order of output

POOP's own `stdout` and `stderr` are flushed before the child starts, so a
child that is not captured prints after what the program printed before.

## 5. Holding the class to the module

The test asserts `Subprocess`'s messages are `subprocess.__all__` minus the
names ADR 277 leaves out, and runs every child with `sys.executable`.
