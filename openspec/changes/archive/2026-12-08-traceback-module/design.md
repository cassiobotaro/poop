# Design

The decision, its alternatives and its consequences are ADR 273
(`doc/adr/0273-traceback-is-an-injected-class-formatting-a-caught-error.md`). This file keeps what is specific to the change.

## 1. `Traceback` is built like `Getpass`

`poop/types/traceback_.py` holds a `@final` class `Traceback(Object,
name="Traceback")` with `__slots__ = ()`, a `__new__` that refuses and the
three functions as `@staticmethod`s. `poop/transformers/traceback_.py` holds
`NAMESPACE = {"Traceback": Traceback}`, added to `_BINDING_SOURCES`, which
also reserves the name against shadowing.

## 2. ADR 93's renderer, reused

The caught exception is turned into the `ExecutionError` the executor would
raise for it: `describe` for the sentence, `program_frames` (the executor's
`_frames`, made public) for the frames, and `chain_links` for the chain.
`report.format_traceback` renders it as plain text with `_traceback_segments`,
so the layout cannot drift from the uncaught report. `report` is imported
inside the function, so `rich` loads only when a program formats a traceback.

The program's namespace is the globals of the nearest frame outward that is
neither POOP's nor the standard library's, by the test `Logging` already used,
now `poop/types/_internal.py`.

## 3. Sources

`Interpreter.run_source` and `run_source_repl` keep the source under
`_poop_sources` in the namespace, by filename. The `_poop_` prefix is
reserved, so no program reaches it, and the REPL's namespace keeps every
input, so a method defined at an earlier prompt is quoted.

## 4. `import traceback`

`no_import`'s table of mirrored modules gains `traceback`, with its sentence.
