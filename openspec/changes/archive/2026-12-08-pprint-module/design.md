# Design

The decision, its alternatives and its consequences are ADR 153
(`doc/adr/0153-pprint-is-an-injected-class-mirroring-the-pprint-module.md`).
This file keeps what is specific to the change.

## 1. `Pprint` is built like `Textwrap`

`poop/types/pprint_.py` holds a `@final` class `Pprint(Object, name="Pprint")`
with `__slots__ = ()`, a `__new__` that refuses, `PrettyPrinter` as a class
attribute and its functions as `@staticmethod`s.
`poop/transformers/pprint_.py` holds `NAMESPACE = {"Pprint": Pprint}`, added
to `_BINDING_SOURCES`.

## 2. Crossing a value

`_native(value, memo)` builds what `pprint` lays out. `NoneClass`, `Boolean`,
`Int`, `Float`, `Complex`, `Decimal`, `Fraction`, `Str`, `Bytes` and
`ByteArray` cross as their natives, whose `repr` is POOP's. `List` and `Dict`
are entered in `memo` before their elements, so sharing and cycles survive;
`Tuple`, `Set`, `FrozenSet` and `FrozenDict` are entered after. Anything else
crosses as itself and `pprint` shows its POOP `repr`. A `<Recursion on list
with id=…>` in the text is replaced by `[...]` (`{...}` for a dict).

## 3. Settings and refusals

`_printer` builds a native `PrettyPrinter` with every setting guarded:
`indent` and `width` through `an_int`, `depth` through `an_int` with `None`
as its default, and the four flags as `bool`s. CPython's `ValueError`s for a
wrong value get the message in front (`#pformat's indent must be >= 0`).
`stream` keeps its place and must be absent. `pprint` prints the formatted
text with `print`, so it reaches the console of the call.

## 4. `import pprint`

`no_import`'s table of mirrored modules gains `pprint` and its sentence.
