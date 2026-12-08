# Design

The decision, its alternatives and its consequences are ADR 128
(`doc/adr/0128-operator-is-an-injected-class-mirroring-the-operator-module.md`).
This file keeps what is specific to the change.

## 1. `Operator` is built like `Itertools`

`poop/types/operator_.py` holds a `@final` class `Operator(Object,
name="Operator")` with `__slots__ = ()`, a `__new__` that refuses, its
functions as `@staticmethod`s and the three getter classes as attributes.
`poop/transformers/operator_.py` holds `NAMESPACE = {"Operator": Operator}`,
added to `_BINDING_SOURCES`, which also reserves the name against shadowing.

## 2. Native where POOP keeps the operator, a send where it does not

The binary and in-place operators call `operator`'s own function on the POOP
operands, which answer through their own `__add__` and kin. The rest send the
message POOP replaced the operator with, through `getattr`, so a receiver that
lacks it is refused as any send is.

## 3. `is_none` and `not_`

`PoopMeta` answers both class-side, and a data descriptor on the metaclass is
found before the class's own entry. `_OperatorMeta(PoopMeta)` replaces the two
with class-side messages that take the operand.

## 4. The getters

`Attrgetter`, `Itemgetter` and `Methodcaller` are POOP classes cloaked as
`attrgetter`, `itemgetter` and `methodcaller`. Each keeps what it was built
with and defines `__call__`, which takes exactly one positional argument,
refused otherwise in CPython's words. `a_key` accepts anything callable, so
each goes where a block goes.

## 5. `import operator`

`no_import`'s table of mirrored modules gains `operator`, with its sentence.
