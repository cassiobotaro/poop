# 217. Pickle loads any global Python's pickle loads

Date: 2026-12-12

## Status

Accepted

Amends [168. Pickle is an injected class mirroring part of the pickle module](0168-pickle-is-an-injected-class-mirroring-part-of-the-pickle-module.md)

Amends [169. Shelve is an injected class mirroring part of the shelve module](0169-shelve-is-an-injected-class-mirroring-part-of-the-shelve-module.md)

Amended by [232. Pickle runs a foreign global in a process of its own](0232-pickle-runs-a-foreign-global-in-a-process-of-its-own.md)

## Context

ADR 168 held `Pickle.loads` to an allow-list: the natives POOP's values are written as, and the running program's own classes. Every other name the data spelt was refused before it was imported, with `refused to load os.system — only POOP's values and the program's own classes are loaded`. ADR 169 read a shelf through the same reader. A pickle a Python program wrote of a `collections.OrderedDict`, or one that rebuilds a value through `operator` or `getattr`, did not load, though Python loads it.

POOP is Python with stronger object orientation. Its one legitimate limit is introspection and the interpreter's internals, and the boundary that hands a program no native Python object. Python's `pickle` runs what the data calls; that is Python's behaviour, documented as such, and holding it back was a premise POOP added.

The boundary is still there. What `pickle` rebuilds is walked into POOP values on its way in, and a Python function or a class POOP has no twin for is not a POOP value. Before this decision the walk let a native class through as it was: `Pickle.loads(b"cbuiltins\nset\n.")` answered Python's own `set` class.

ADR 168 also said `encoding` is one of ADR 46's four encodings. ADR 214 superseded ADR 46, so `encoding` and `errors` already take every encoding and handler Python has.

## Decision

`loads`, `load` and `Unpickler.load` find each global as Python's `Unpickler.find_class` finds it: the module is imported and the name read from it, with `fix_imports` mapping Python 2's names for protocols below 3. Data that calls `os.system` runs it, as in Python.

A name under `__main__` is found among the running program's top-level classes, as Python finds it in the script that runs, so a pickle Python wrote of an instance of its own `Point` loads in a POOP program that defines `Point`. A name the program does not define is refused with `this program defines no class named Point`, as a class reference POOP wrote is.

A failure is Python's. A module no one has is `ModuleNotFoundError: No module named 'nope'`, a name the module lacks `AttributeError: module 'os' has no attribute 'nope'`, and data a class refuses fails as that class fails: `Decimal(1, 2)` rebuilt from crafted bytes is a `TypeError`, a zone no database holds a `KeyError`. `pickle`'s own failure is still `Pickle.UnpicklingError`.

What was read comes back as POOP values, as before. A value no POOP type twins is refused at that boundary with `Pickle.UnpicklingError`, in the words `dumps` refuses one with: `cannot load a builtin_function_or_method — only POOP's values and the program's own classes are loaded`, and `cannot load the class OrderedDict — …` for a class the program did not write.

A shelf reads through the same reader, so it loads what `Pickle.loads` loads.

## Consequences

- A pickle from elsewhere runs code the program never wrote, as it does in Python. Loading data one does not trust is unsafe in POOP as it is in Python.
- A Python program's pickles load in POOP wherever what they rebuild has a POOP twin; a `dict` subclass comes back as a `dict`, as the bridge answers every subclass of a native it twins.
- `ImportError` and `ModuleNotFoundError` are not mirrored: a handler catches them with `Exception`, and `kind()` answers `Exception`.
- The test that held `loads` to its allow-list is replaced by tests of Python's resolution and of the boundary.
