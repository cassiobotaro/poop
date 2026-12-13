# 315. Pickle runs a foreign global in a process of its own

Date: 2026-12-12

## Status

Accepted

Amends [300. Pickle loads any global Python's pickle loads](0300-pickle-loads-any-global-python-s-pickle-loads.md)

Amended by [324. Pickle asks a program's find_class](0324-pickle-asks-a-program-s-find-class.md)

## Context

ADR 300 had `Pickle.loads` find every global the data names in the interpreter that runs the program. A global reaches more than the system: it reaches that interpreter. Three pickles showed it.

- `builtins.exec` of `import poop.types.int as m; m.Int.__add__ = lambda a, b: m.Int(42)` made `1 + 1` answer `42` for the rest of the program.
- The walk into POOP values let through any value whose class is a POOP class. `poop.types.block.Block` over `functools.partial(eval, "__import__('sys')")` came back as a block, and calling it answered the interpreter's own `sys` module.
- `pickle` hands a class's `__setstate__` and `__init__` the natives it read. A program class's `__setstate__` was handed Python's `eval`.

POOP is Python with stronger object orientation, and its one legitimate limit is introspection and the interpreter's internals. Running what the data calls is Python's behaviour, and reaching into the interpreter that runs the program is what that limit forbids.

## Decision

Data that names only the natives POOP's values are written as is read in the program's interpreter, by a reader that refuses every other global. Those natives are `bytes`, `bytearray`, `complex`, `set`, `frozenset`, `frozendict`, the five `datetime` types, `Decimal`, `Fraction` and `ZoneInfo`, with `_codecs.encode`, `copyreg.__newobj__` and `getattr` as protocols below 4 write `bytes`, an instance and a zone. `Fraction`, a Python class, and the two Python functions are stand-ins made for the one load, and `pickle`'s `BUILD` cannot change a class.

Data that names any other global is read again from where it starts, in a Python process of its own (`python -I`). The process shares the program's standard streams and directory, so `os.system` prints where the program prints. What the data calls runs there, and nothing it does reaches the program's interpreter. The process answers what it read written again with only those natives, and the program's interpreter reads that answer with the same reader. A value no POOP type twins is refused there, as before: `cannot load a module — only POOP's values and the program's own classes are loaded`.

A name under `__main__` and a class reference POOP wrote are still found among the running program's top-level classes. `pickle` no longer makes their instances. It records how the data makes each one, and once the data is read the instance is made in the program from POOP values. The class is called if the data called it, and made by `__new__` if the data only made one. Its state goes to its `__setstate__` if it has one, and into its attributes if not. A program class is never handed a native, so data that hands one a value no POOP type twins is refused.

A failure in the process of its own is raised in the program. A builtin exception is raised as it was, so `No module named 'nope'` is still a `ModuleNotFoundError`. `pickle`'s own failure is `Pickle.UnpicklingError`, and any other names the exception: `reading the data raised JSONDecodeError: …`. Data that calls `sys.exit(3)` ends the program with code 3, as in Python, and a process that ends with no answer is `the process that read the data ended with code 3`.

`Unpickler.load` reads such data from where the value starts, and leaves the file where the value ends. A file that cannot seek back, such as a pipe, refuses it with `cannot load os.getcwd from a file that cannot seek back — data that names it is read again, in a process of its own`.

## Consequences

- A pickle that names a foreign global starts a Python process, which costs milliseconds; data POOP wrote names none.
- A side effect the data has on the process's own state stays there. `setattr` on a `__main__` class sets it on the process's stand-in, and the program's class is left as it was.
- The program's classes run their `__init__` and `__setstate__` after the whole value is read, not while `pickle` reads it.
- A stream whose later pickle refers to the memo of an earlier one reads that pickle in the program's interpreter only; read again elsewhere, it does not find the earlier memo.
- ADR 300's tests stand. New tests hold the three pickles above to a refusal or to no effect on the program.
