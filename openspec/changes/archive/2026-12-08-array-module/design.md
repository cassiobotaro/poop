# Design

The decision, its alternatives and its consequences are ADR 146
(`doc/adr/0146-array-is-the-array-type-and-carries-the-array-module.md`).
This file keeps what is specific to the change.

## 1. The type

`poop/types/array_.py` holds a `@final` class
`Array(_OrderedMixin, _ValueEqMixin, _IterableMixin[Object], Object, name="array")`
whose `_value` is the native `array.array`, so equality and ordering compare
natives as CPython does (`array('i', [1]) == array('d', [1.0])`), and
`_faithful` hands the native to a builtin that reads a buffer. `__hash__` is
`None`, as in Python. `typecodes` is a `Tuple` of `Str` class attribute, and
`ArrayType` is set to the class itself after it is built, past
`PoopMeta.__setattr__`.

`poop/transformers/array_.py` holds `NAMESPACE = {"Array": Array}`, added to
`_BINDING_SOURCES`, which also reserves the name against shadowing.

## 2. Elements

`__iter__` wraps each native through `to_poop`, so every collection message
from `_IterableMixin` sees POOP values. `iter` answers `ArrayIterator`, an
`_IteratorBase` named `arrayiterator`, as CPython's is. A value going in passes
`_element`, which unwraps it with `to_python` and checks it against the type
code's kind (integer, real, complex, one character) before CPython sees it. A
search (`count`, `index`, `remove`, `includes`) unwraps with `_searched` and
checks nothing, so a value of another kind is simply not found, as in Python.

## 3. Files

`tofile` and `fromfile` read the native file off a `File` opened in binary
mode (`File._binary`), and refuse anything else. `fromfile`'s `EOFError`
(`read() didn't return enough bytes`, a call) is reworded; the items read stay
appended, as in Python.

## 4. Refusals

`_answer` raises CPython's `OverflowError`, `ValueError` and `TypeError` as
their mirrors with CPython's sentence, for what names no forbidden construct.
Indexing and removal reuse `_at.py`'s sentences, as `list` does.
