# Design

The decision, its alternatives and its consequences are ADR 130
(`doc/adr/0130-dataclass-is-the-one-decorator-a-class-takes.md`). This file
keeps what is specific to the change.

## 1. The decorator runs CPython's and adapts what it wrote

`poop/types/dataclasses_.py`'s `dataclass` takes `dataclasses.dataclass`'s
options, turns each POOP `bool` into a native one, and calls it. It snapshots
the class dict first, so it knows which entries `dataclasses` wrote: those
comparisons are wrapped to answer a POOP `bool`, a frozen `__setattr__` and
`__delattr__` re-raise as the mirror, and a written `__repr__` becomes the
`__str__` when no program class in the MRO defines one. `replace` is added as
a `message` unless the class has its own.

## 2. Where the names live

`poop/transformers/dataclasses_.py` injects `dataclass`, `field`, `KW_ONLY`,
`InitVar` and `Dataclasses`. `Dataclasses` is built like `Math`, with its own
`dataclass` and `field` that delegate, so `cloak` names them after the class.

## 3. Conversions

`field` unwraps its flags and takes `metadata` as a POOP `dict`. `Field`
wraps `dataclasses.Field` with read-only attributes. `asdict` and `astuple`
walk the fields themselves, since `dataclasses` deep-copies anything that is
not a native container, and rebuild POOP `list`, `tuple` and `dict` values.
`make_dataclass` passes `decorator=` so the class goes through the same
adaptation, with `Object` as its default base.

## 4. The validator

`no_decorator` checks a class's `decorator_list` separately: a bare `dataclass`
or a call whose callee is the bare name `dataclass` passes. Method decorators
keep ADR 18's rule unchanged.
