# Design

The decision, its alternatives and its consequences are ADR 145
(`doc/adr/0145-struct-is-the-struct-type-and-carries-the-struct-module.md`).
This file keeps what is specific to the change.

## 1. One name, two sides

`poop/types/struct_.py` holds a `@final` class
`Struct(Object, metaclass=_StructModule, name="Struct")` whose instance holds
a native `struct.Struct` in `_native`. `_StructModule` subclasses `PoopMeta`,
as `EnumType` does, and declares the module's six functions as `class_side`
messages. A `class_side` is a data descriptor on the metaclass, so
`Struct.pack` reads it ahead of the method in the class body, while
`Struct(">I").pack` finds the method, since an instance's lookup never reaches
the metaclass. `PoopMeta.__getattribute__` refuses a plain function read off a
class, but the class-side read answers a block, so it passes.

`poop/transformers/struct_.py` holds `NAMESPACE = {"Struct": Struct}`, added
to `_BINDING_SOURCES`, which also reserves the name against shadowing.

## 2. Natives

`pack` hands each value through `to_python`, and `unpack` wraps each native
through `to_poop`, so a `?` code answers a `bool` and an `s` code a `bytes`.
`iter_unpack` answers `UnpackIterator`, an `_IteratorBase` named
`unpack_iterator` as CPython's is, over the wrapped records.

## 3. Refusals

`_format`, `_buffer`, `_writable` and `_offset` check kinds before the call,
since CPython's sentences name a call and a position or nothing at all.
`_answer` raises `struct.error` as the `StructError` mirror
(`module_mirror(struct.error, "Exception")`, exposed as `Struct.error`) and
CPython's `OverflowError` (a float too large for `e` or `f`) as its mirror.

## 4. Attributes

`size` is a `@property` with no setter, and `Struct` joins
`tests/test_python_attributes.py`'s `_MIRRORS` beside a native
`struct.Struct`. `format` is not defined: `Object.format` answers it, as ADR
115 decides for every message `object` answers.
