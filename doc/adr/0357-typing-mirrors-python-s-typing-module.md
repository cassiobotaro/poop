# 357. Typing mirrors Python's typing module

Date: 2026-12-13

## Status

Accepted

Amends [288. numbers, threading, inspect, wsgiref and turtle stay out](0288-numbers-threading-inspect-wsgiref-and-turtle-stay-out.md)

Amended by [358. Generic classes and type aliases are written as in Python](0358-generic-classes-and-type-aliases-are-written-as-in-python.md)

Amended by [367. A Python object refuses a message in POOP's words](0367-a-python-object-refuses-a-message-in-poop-s-words.md)

## Context

ADR 356 lets an annotation be written in Python's own notation, `xs: list[int]` included. The names a Python annotation reads beyond the builtins come from `typing`, which ADR 288 kept out with `inspect` and `ast`. The project owner chose to follow Python here: generic notation stays inside annotations, and a `Typing` class brings `Optional`, `Callable` and the rest. Without it, a dataclass field annotated `Typing.ClassVar[int]` would be read as an ordinary field, since Python 3.15 evaluates an unknown name in an annotation to a forward reference rather than refusing it.

## Decision

`Typing` is an injected class with no instances mirroring the `typing` module, and `import typing` is refused in favour of it.

- The names an annotation reads, `Optional`, `Union`, `Callable`, `ClassVar`, `Final`, `Annotated`, `Literal`, `Any`, `Self`, `Never` and the rest, including the deprecated aliases such as `List` and `Dict`, are `typing`'s own objects, so `dataclass` and anything else that evaluates an annotation reads them as Python does.
- `Typing.TYPE_CHECKING` is false.
- `cast` and `assert_type` answer their value, `assert_never` raises `AssertionError` with the value shown as Python shows it, and `reveal_type` writes `Runtime type is 'int'` to standard error and answers its value.
- `TypeVar`, `ParamSpec`, `TypeVarTuple` and `NewType` take a POOP string for the name. What they answer, and every annotation name, is `typing`'s own object: it reads in an annotation and through `str(…)`, and does not answer POOP's messages, as a `field(…)` does not.
- `overload`, `final`, `override`, `no_type_check`, `disjoint_base` and `dataclass_transform` are `typing`'s decorators, and hand back what they mark.
- `get_type_hints`, `evaluate_forward_ref`, `get_origin`, `get_args`, `get_overloads`, `clear_overloads`, `get_protocol_members`, `is_protocol`, `is_typeddict` and `ForwardRef` are left out: they read annotations back, which is the introspection ADR 288 guards.
- `Generic`, `Protocol`, `runtime_checkable`, `NamedTuple`, `TypedDict` and `TypeAliasType` are left out: each builds a class through a subscripted base, which ADR 356 still refuses outside an annotation, or through a metaclass of its own.
- A subscript outside an annotation stays refused, so `Typing.cast(list[int], value)` and `IntList = list[int]` have no POOP form.

## Consequences

- A Python program whose annotations use `typing` carries over to POOP with `Typing.` before each name, and a dataclass's `ClassVar` field stays a class variable.
- A generic class, a protocol, a `TypedDict` and a type alias still have no POOP spelling.
