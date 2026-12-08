# Design

The decision, its alternatives and its consequences are ADR 101
(`doc/adr/0101-datetime-types-are-injected-under-their-own-names.md`).
This file keeps what is specific to the change.

## 1. One module, five wrappers

`poop/types/datetime_.py` holds the five classes. Each concrete class declares
one slot, `_value`, holding the native `date`, `time`, `datetime`,
`timedelta` or `timezone`. What they share lives in three private mixins, as
the other wrappers' shared bases do, so the cloak names the class that answers
a wrong-arity call: `_Temporal` (text, hash, equality, order, arithmetic),
`_Calendar` (what `date` and `datetime` share) and `_Clock` (what `time` and
`datetime` share). `DateTime` subclasses `Date`, as `datetime` subclasses
`date`.

`poop/transformers/datetime_.py` holds `NAMESPACE` with the five names, added
to `_BINDING_SOURCES`, which also reserves them against shadowing.

## 2. Building a value

A program calls the class: `__init__` guards each argument's kind and hands
the natives to `datetime`. Inside POOP a wrapper is built from a native with
`_of`, which skips `__init__`. The bridge (`to_poop`, `to_python`) maps each
native to its wrapper, `datetime` before `date`.

## 3. Arguments

Integer fields take an `int`; a `bool` is refused. `TimeDelta`'s fields and
the timestamps take an `int` or a `float`. A `tzinfo` is a `TimeZone` or
`none`. Text is a `str`. `replace`'s absent argument keeps the field, as
Python's does.

## 4. Operators

`_arith` hands both natives to the `operator` function; a `TypeError` from
`datetime` means Python has no such operation, and the wrapper answers
`NotImplemented`, so POOP's binary refusal names the receiver and operand.
The one exception is two `DateTime`s, naive against aware: Python's sentence
(`can't subtract offset-naive and offset-aware datetimes`) is raised as the
mirror. Ordering answers `NotImplemented` across `Date` and `DateTime`, as
Python refuses it, and `TimeZone` has no order. `divmod` and `abs` are
messages of `TimeDelta`, as they are of `Int`, and unary minus is
`negated()`.

## 5. Text

`str` is Python's. `repr` is Python's with `datetime.<type>` rewritten to the
injected names, so a value reads back as the POOP expression that builds it.

## 6. Constants

`min`, `max`, `resolution` and `TimeZone.utc` are set on each class after it
exists, with `type.__setattr__`, since each is a value of the class.
