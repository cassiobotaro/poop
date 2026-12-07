# Design

The decision, its alternatives and its consequences are ADR 97
(`doc/adr/0097-decimal-is-the-decimal-type-and-carries-the-decimal-module.md`).
This file keeps what is specific to the change.

## 1. The injected name is the wrapper class

Unlike `Int`, whose name `int` is an alias whose call is a converter,
`Decimal` is reached under its own name, so the class itself is bound in
`NAMESPACE = {"Decimal": Decimal}`. Its `__init__` takes either a native
`decimal.Decimal` (the library's own construction) or what a program writes,
converted through `to_python`. The module's constants are class attributes and
its functions `@staticmethod`s, the shape `Math` uses, so they resolve on the
class through `PoopMeta`.

## 2. Operators answer `NotImplemented` for anything but `Decimal`, `int`, `bool`

`Int._arith` and `Float._arith` already answer `NotImplemented` for an
operand they do not know, so `1 + Decimal(2)` reaches `Decimal.__radd__`, and
`1.5 + Decimal(2)` finds no taker and raises CPython's `TypeError`, which
`poop_message` words as for any other pair. `Decimal` joins
`_NumericCompareMixin` with its native payload as `_order_value`, so the
mixin's comparisons hand `decimal` an `int`, a `float` or a `Decimal`, which it
compares exactly.

## 3. Every native call goes through `native_answer`

`decimal_signals.native_answer` runs the native call and re-raises: a signal as
its mirror, worded from the condition CPython lists (`DivisionUndefined` for
`0 / 0` though the class raised is `InvalidOperation`); a `TypeError` or
`ValueError` as the mirror with CPython's sentence, which names a kind or a
range, except the rounding refusal, which is reworded to name
`Decimal.ROUND_HALF_UP`.

## 4. Signals are mirrors kept out of `MIRRORS`

`exceptions._build` becomes `build_mirror(native, parent)`, which registers in
`NATIVE_TO_POOP` but leaves `MIRRORS` to its caller: `MIRRORS` is what the
exception transformer turns into bare names, and `InvalidOperation` is
`decimal.InvalidOperation` in Python, so it is `Decimal.InvalidOperation` here.

## 5. A `SignalDict` holds its context

CPython's signal dict points into its context's memory without a reference to
it. A `SignalDict` read off a context nothing else holds would read freed
memory, so the POOP `SignalDict` keeps the context and asks it for the dict on
every message.

## 6. `localcontext` answers an object `With` enters

`Decimal.localcontext(ctx, **settings)` answers a small object whose
`__enter__` answers the native local context wrapped as a `Context` and whose
`__exit__` restores the previous one, so `With(lambda:
Decimal.localcontext(prec=3)).do(lambda ctx: …)` reads as Python's `with`.
