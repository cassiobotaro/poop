# 125. dataclass is the one decorator a class takes

Date: 2026-12-08

## Status

Accepted

Amended by [259. A decorator is any expression, as in Python](0259-a-decorator-is-any-expression-as-in-python.md)

Amended by [297. Two dataclasses of different classes are unequal in POOP's false](0297-two-dataclasses-of-different-classes-are-unequal-in-poop-s-false.md)

## Context

A POOP program that wanted a record wrote its `__init__`, its `__repr__` and its comparisons by hand. The project owner asked for Python's `dataclasses` module.

A Python program declares a dataclass with a decorator, `@dataclass` or `@dataclass(frozen=True, order=True)`. `no_decorator` accepted only a bare `@staticmethod`, `@classmethod` or `@property` (ADR 18), on the reasoning that a bare decorator is definition and a called one is a runtime operation. Three shapes were weighed:

- `@dataclass` as Python writes it, bare or called with its options;
- `@dataclass` bare only, as the three method decorators are, which leaves `frozen`, `order`, `slots` and `kw_only` out;
- a base class, `class Point(Dataclass)`, which no Python program writes and which cannot take options, since `no_class_keyword` refuses class keywords (ADR 19).

The project owner's rule for mirrored modules is that POOP spells what Python spells. The options of `@dataclass(...)` configure the class being defined, as its body does, so the called form is definition too, where `@property(...)` would call `property` at run time.

`dataclasses` writes the methods it generates after the class is built, so `PoopMeta` (ADR 37) never sees them, and they answer natives: `(a == b).print()` would be told that a `bool` has no `print`.

## Decision

`no_decorator` accepts one decorator on a class: `dataclass`, as a bare name or as a call of it. Every other decorator on a class is refused with `decorator @x is forbidden on a class — only @dataclass and @dataclass(...) are allowed`, and `@dataclass` on a method is refused as any other decorator there is.

`dataclass`, `field`, `KW_ONLY` and `InitVar` are injected under Python's spelling, as `enum`'s names are (ADR 103): a class body uses them. The module's functions are messages of `Dataclasses`, a class with no instances, as `math`'s are of `Math` (ADR 94): `fields`, `asdict`, `astuple`, `replace`, `is_dataclass` and `make_dataclass`, with `dataclass`, `field`, `Field`, `FrozenInstanceError`, `InitVar`, `KW_ONLY` and `MISSING` as its attributes, so it holds every name in `dataclasses.__all__`.

`dataclass` runs CPython's `dataclasses.dataclass` and then adapts what it generated. A generated comparison answers a POOP `bool`. A generated `__repr__` is also the class's `__str__` unless a program's class in the MRO defines one, since `Object.__str__` would otherwise answer `<Point>` where Python falls back to the `repr`. A frozen instance's refusal is raised as `Dataclasses.FrozenInstanceError`, an `AttributeError` mirror, with `dataclasses`' sentence. An instance answers `replace(**changes)`, Python 3.13's `__replace__` sent as a message (ADR 13).

A field is an attribute, `p.x`, and so is every entry of a `Field` (ADR 114). `asdict` and `astuple` rebuild POOP `list`, `tuple` and `dict` values as `dataclasses` rebuilds Python's. `make_dataclass` builds on `Object` unless `bases` names others.

`import dataclasses` is answered with `import is forbidden — dataclasses is already in scope as dataclass, field, KW_ONLY, InitVar and Dataclasses, as in @dataclass over class Point(Object)`.

## Consequences

- ADR 18's distinction between definition and run time still holds for methods. A class now takes one decorator, and its called form is allowed because its arguments are definition.
- A program can no longer bind any of the five names (`no_namespace_shadow`).
- `InitVar[int]` and `ClassVar[int]` are refused by `no_subscript`. `InitVar` is written bare, which `dataclasses` also accepts, and a class constant is written without an annotation.
- `__post_init__` is legal, since `no_dunder_def` refuses only the lookup, creation and descriptor protocols (ADR 17).
- `Object.set_attr` and `del_attr` let `FrozenInstanceError` through instead of rewording it as a value that holds no state.
