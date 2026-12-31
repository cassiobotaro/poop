# 168. Pickle is an injected class mirroring part of the pickle module

Date: 2026-12-08

## Status

Accepted

Amended by [217. Pickle loads any global Python's pickle loads](0217-pickle-loads-any-global-python-s-pickle-loads.md)

Amended by [241. Pickle asks a program's find_class](0241-pickle-asks-a-program-s-find-class.md)

Amended by [242. Pickle writes enum members and named tuples](0242-pickle-writes-enum-members-and-named-tuples.md)

Amended by [244. Pickle names a program class as Python does](0244-pickle-names-a-program-class-as-python-does.md)

Amended by [308. Pickle writes what a class reduces to](0308-pickle-writes-what-a-class-reduces-to.md)

Amended by [359. Logging holds handlers](0359-logging-holds-handlers.md)

## Context

A POOP program that keeps its objects between runs can write them with `Json`, which keeps no class: an instance comes back, at best, as a `dict`. `import pickle` is refused (ADR 9).

Python's `pickle` rebuilds whatever the data names: `loads` imports any module and calls any function the bytes spell, so a pickle from elsewhere runs code the program never wrote. POOP confines a program to an allow-list of builtins (ADR 40); an unrestricted `loads` would hand it every module back. A POOP value is also a wrapper (`Int`, `List`) cloaked as its builtin, which `pickle` cannot write by name.

`pickle.__all__` holds `dumps`, `loads`, `dump`, `load`, `Pickler`, `Unpickler`, the three exceptions, `PickleBuffer`, the two protocol constants and the opcodes.

The project owner chose to restrict `loads` to POOP's values and the program's own classes, over mirroring `pickle` whole or leaving it out.

## Decision

`Pickle` is injected into every program beside the other injected classes. It has no instances.

- `dumps(obj, protocol, *, fix_imports)` walks the value with a memo, as `deepcopy` does, and writes its native twin: a `List` as a `list`, a `Dict` as a `dict`, a `Decimal` as `decimal.Decimal`, and so on. The bytes are those `pickle.dumps` answers for the twin, and a cycle or a shared part is kept.
- An instance of a class the program defines, whose bases are the program's own classes and `object`, is written as Python writes an instance: `copyreg.__newobj__` over its class and its attributes as a state `dict`. The class itself is written as a reference, `class:` and its name, through `persistent_id`.
- `loads(data, *, fix_imports, encoding, errors)` reads with an `Unpickler` whose `find_class` answers only the natives POOP's values are written as: `set`, `frozenset`, `frozendict`, `bytearray`, `bytes` and `complex`; `datetime`'s five types, `Decimal`, `Fraction` and `ZoneInfo`; and `copyreg.__newobj__` and `_codecs.encode`, which older protocols write instances and `bytes` with. `builtins.getattr` is answered only for the one pair a `ZoneInfo` is written with. Every other name is refused before it is imported, with `Pickle.UnpicklingError`: `refused to load os.system — only POOP's values and the program's own classes are loaded`.
- A class reference is found by name among the globals of the running program, read from the stack, and must be a class that program defined. What was read is walked back into POOP values, the instances' attributes included.
- `dump` and `load` do the same through a `File` opened as bytes. `Pickler(file, protocol, fix_imports)` answers `dump` and `clear_memo`, and `Unpickler(file, *, fix_imports, encoding, errors)` answers `load`; each keeps its memo between calls, as Python's do.
- `PickleError`, `PicklingError` and `UnpicklingError` are mirrors under `Exception`, `HIGHEST_PROTOCOL` and `DEFAULT_PROTOCOL` are `int`s, and the opcodes are `bytes`.
- `encoding` is one of ADR 46's four encodings.

Refused by `dumps`, with `Pickle.PicklingError`: a value no POOP type twins (a block, a file, a `Counter`, a `deque`, a named tuple); a class POOP or Python defines; an instance of a program class built over a builtin or an exception, whose payload its attributes do not hold; and a class made inside a method, which no name finds again.

Left out: `PickleBuffer`, `buffer_callback` and `buffers`, since no POOP value hands out an out-of-band buffer; and the hooks a subclass overrides, `persistent_id`, `persistent_load`, `find_class`, `reducer_override` and `dispatch_table`, since `Pickler` and `Unpickler` are final POOP types and `find_class` is where the restriction lives.

A wrong kind is refused in POOP's words, naming the message, as ADR 38 asks: `Pickle.dumps(1, "x")` answers `#dumps's protocol must be an int, got a str`. A failure `pickle` raises keeps its sentence: truncated data is `Pickle.UnpicklingError` reading `pickle data was truncated`, an unknown protocol a `ValueError`, empty data an `EOFError`.

## Consequences

- `import pickle` is answered with `import is forbidden — pickle is already in scope as Pickle, as in Pickle.dumps(xs)`. The general sentence lists `Pickle` among the injected names.
- A program's own class named `Pickle` is refused as a shadow of an injected name.
- Loading data from elsewhere runs no code the program did not write; the classes it can rebuild are the listed natives and the program's own.
- A pickle a POOP program writes of builtins loads in Python, and Python's pickles of builtins load in POOP. One holding a program class names it by a reference that Python's `pickle` reads only with a `persistent_load` of its own.
- A program class is found by name in the program that loads it: renaming the class, or loading from another program that does not define it, fails with `this program defines no class named Point`.
- `tests/test_types/test_pickle.py` holds `Pickle` to `pickle.__all__` less `PickleBuffer`: a name a later Python adds fails it until `Pickle` answers it.
