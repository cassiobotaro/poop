# Design

The decision, its alternatives and its consequences are ADR 285
(`doc/adr/0285-atexit-runs-a-program-s-handlers-when-the-interpreter-exits.md`). This file keeps what is specific to the change.

## 1. `Atexit` is built like `Keyword`

`poop/types/atexit_.py` holds a `@final` class `Atexit(Object, name="Atexit")`
with `__slots__ = ()`, a `__new__` that refuses, and `register` and
`unregister` as `@staticmethod`s.

## 2. The list and the hook

The module keeps `_handlers`, a list of `(block, args, kwargs)`.
`run_exit_handlers` pops and runs them until the list is empty, printing
`describe(exc)` for a block that raises. The module registers
`run_exit_handlers` with Python's `atexit` once, when POOP loads it. `register`
guards the block with `a_block`.
