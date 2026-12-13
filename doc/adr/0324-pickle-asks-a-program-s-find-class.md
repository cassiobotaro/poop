# 324. Pickle asks a program's find_class

Date: 2026-12-13

## Status

Accepted

Amends [239. Pickle is an injected class mirroring part of the pickle module](0239-pickle-is-an-injected-class-mirroring-part-of-the-pickle-module.md)

Amends [315. Pickle runs a foreign global in a process of its own](0315-pickle-runs-a-foreign-global-in-a-process-of-its-own.md)

## Context

ADR 239 left out the hooks a subclass of `Pickler` or `Unpickler` overrides: `persistent_id`, `find_class`, `reducer_override` and `dispatch_table`. Nothing refused the subclass, though. A program could write `class Safe(Pickle.Unpickler)` with a `find_class` that refuses every global, and `Safe(f).load()` ignored it: data naming `os.system` ran it. Python's documentation gives that override as the way to restrict what a pickle may load, so a program that followed it believed itself protected and was not.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. Since ADR 315, a pickle that names a global other than POOP's natives is read in a Python process of its own, where the program's override cannot run.

## Decision

- A program's subclass of `Unpickler` that overrides `find_class` is asked about each global the data names, with the module and the name as `str`s, before any global it lets through is read. A global read elsewhere stands in, while the data is walked, for something that takes any call, so every global is put to the override first; the process of its own then reads only the globals the override was asked about, as the ones it answered.
- The mirror's own `find_class(module, name)` answers one of the program's classes for `__main__`, as Python finds a class in the script that runs, and for any other module a `global`, printed `<global os.getcwd>`, which a program cannot build. An override answers one of those or raises; any other answer is refused with `TypeError`.
- A program class, which POOP writes as a reference where Python writes the global `__main__.Point`, is put to the override as `__main__` and its name.
- A program's `persistent_id`, on a subclass of `Pickler`, is handed each value written, and a value it answers that is not `None` is written as the reference. A program's `persistent_load`, on a subclass of `Unpickler`, is handed each reference read and answers the value that stands in its place. The mirror's own are Python's: `persistent_id` answers `None`, and `persistent_load` raises `UnpicklingError`.
- `reducer_override` and `dispatch_table` stay out: they hand Python's pickler a function to call that is no POOP value. A subclass of `Pickler` that defines either is refused when built, with `TypeError`.

## Consequences

- A restricting `find_class` restricts, as in Python.
- A `global` names a module that may not exist: Python's `find_class` imports the module when it is asked, and POOP's when the data is read.
- A reference a program's `persistent_load` reads, in data that also names a global read in a process of its own, is refused there: that process has no program to ask.
- `tests/test_types/test_pickle.py` holds a restricting `find_class`, one that refuses a later global before an earlier one runs, a program class put to it, and the persistent hooks both ways.
