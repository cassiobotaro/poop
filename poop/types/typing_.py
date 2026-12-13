"""`Typing`: Python's `typing` module, as a class with no instances (ADR 357).

An annotation is written as in Python (ADR 356), so the names inside one are
`typing`'s own: `Typing.Optional[int]` is `typing.Optional[int]` when
something, such as `dataclass`, evaluates the annotation, and nothing at all
until then. The functions a program calls at run time answer as Python's do:
`cast` and `assert_type` answer their value, `assert_never` raises, and the
decorators hand the function back.

Left out:
- `get_type_hints`, `evaluate_forward_ref`, `get_origin`, `get_args`, `get_overloads`,
  `clear_overloads`, `get_protocol_members`, `is_protocol`, `is_typeddict`
  and `ForwardRef`, which read annotations back, as `inspect` does (ADR 288).
- `Generic`, `Protocol`, `runtime_checkable`, `NamedTuple`, `TypedDict` and
  `TypeAliasType`, which build classes through a subscripted base or a
  metaclass of their own.
"""

import sys
import typing
from typing import Never

from poop.types import mirrors
from poop.types._bridge import to_python
from poop.types._message import describe_operand
from poop.types._network import refuse_instances
from poop.types._raw import _faithful
from poop.types.boolean import false
from poop.types.object import Object

# The names an annotation reads, held as `typing`'s own objects: they mean
# something only to what evaluates the annotation.
_ANNOTATION_NAMES = (
    "AbstractSet",
    "Annotated",
    "Any",
    "AnyStr",
    "AsyncContextManager",
    "AsyncGenerator",
    "AsyncIterable",
    "AsyncIterator",
    "Awaitable",
    "BinaryIO",
    "Callable",
    "ChainMap",
    "ClassVar",
    "Collection",
    "Concatenate",
    "Container",
    "ContextManager",
    "Coroutine",
    "Counter",
    "DefaultDict",
    "Deque",
    "Dict",
    "Final",
    "FrozenSet",
    "Generator",
    "Hashable",
    "IO",
    "ItemsView",
    "Iterable",
    "Iterator",
    "KeysView",
    "List",
    "Literal",
    "LiteralString",
    "Mapping",
    "MappingView",
    "Match",
    "MutableMapping",
    "MutableSequence",
    "MutableSet",
    "Never",
    "NoDefault",
    "NoExtraItems",
    "NoReturn",
    "NotRequired",
    "Optional",
    "OrderedDict",
    "ParamSpecArgs",
    "ParamSpecKwargs",
    "Pattern",
    "ReadOnly",
    "Required",
    "Reversible",
    "Self",
    "Sequence",
    "Set",
    "Sized",
    "SupportsAbs",
    "SupportsBytes",
    "SupportsComplex",
    "SupportsFloat",
    "SupportsIndex",
    "SupportsInt",
    "SupportsRound",
    "Text",
    "TextIO",
    "Tuple",
    "Type",
    "TypeAlias",
    "TypeForm",
    "TypeGuard",
    "TypeIs",
    "Union",
    "Unpack",
    "ValuesView",
)

# The rest of `typing.__all__`, each answered by a function below or left out
# for the reason the module docstring gives.
MIRRORED_FUNCTIONS = (
    "TYPE_CHECKING",
    "TypeVar",
    "ParamSpec",
    "TypeVarTuple",
    "NewType",
    "cast",
    "assert_type",
    "assert_never",
    "reveal_type",
    "overload",
    "final",
    "override",
    "no_type_check",
    "disjoint_base",
    "dataclass_transform",
)
# `assert_never` shows at most this much of the value, as Python does.
_SHOWN_AT_MOST = 100

LEFT_OUT = (
    "get_type_hints",
    "evaluate_forward_ref",
    "get_origin",
    "get_args",
    "get_overloads",
    "clear_overloads",
    "get_protocol_members",
    "is_protocol",
    "is_typeddict",
    "ForwardRef",
    "Generic",
    "Protocol",
    "runtime_checkable",
    "NamedTuple",
    "TypedDict",
    "TypeAliasType",
)


def _kind(value: object) -> str:
    """The name of `value`'s class, as Python spells it: a class's is `type`."""
    # Every POOP class has the one metaclass, which Python calls `type`.
    return "type" if isinstance(value, type) else type(value).__name__


def _name(value: object, selector: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s name must be a str, got {describe_operand(value)}"
    )


def _flag(value: object) -> bool:
    return bool(to_python(value))


class Typing(Object, name="Typing"):
    """Python's `typing` module, as a class with no instances."""

    __slots__ = ()

    locals().update({name: getattr(typing, name) for name in _ANNOTATION_NAMES})

    # Never true at run time, as in Python: a type checker reads it as true.
    locals()["TYPE_CHECKING"] = false  # a checker reserves the plain assignment

    def __new__(cls) -> Never:
        refuse_instances("Typing", "Typing.cast(int, value)")

    @staticmethod
    def TypeVar(  # noqa: PLR0913 — `typing`'s own name and parameters
        name: object,
        /,
        *constraints: object,
        bound: object = None,
        covariant: object = False,
        contravariant: object = False,
        infer_variance: object = False,
        default: object = typing.NoDefault,
    ) -> object:
        return typing.TypeVar(  # ty: ignore[invalid-legacy-type-variable] — a program's own name
            _name(name, "TypeVar"),
            *constraints,
            bound=to_python(bound),
            covariant=_flag(covariant),
            contravariant=_flag(contravariant),
            infer_variance=_flag(infer_variance),
            default=default,
        )

    @staticmethod
    def ParamSpec(name: object, /, *, default: object = typing.NoDefault) -> object:
        return typing.ParamSpec(_name(name, "ParamSpec"), default=default)  # ty: ignore[invalid-paramspec] — a program's own name

    @staticmethod
    def TypeVarTuple(name: object, /, *, default: object = typing.NoDefault) -> object:
        return typing.TypeVarTuple(_name(name, "TypeVarTuple"), default=default)  # ty: ignore[invalid-legacy-type-variable] — a program's own name

    @staticmethod
    def NewType(name: object, tp: object, /) -> object:
        """A callable that answers what it is handed, named for a checker."""
        return typing.NewType(_name(name, "NewType"), tp)  # ty: ignore[invalid-newtype] — a program's own name

    @staticmethod
    def cast(typ: object, val: object, /) -> object:  # noqa: ARG004 — `typ` is for a checker
        return val

    @staticmethod
    def assert_type(val: object, typ: object, /) -> object:  # noqa: ARG004 — `typ` is for a checker
        return val

    @staticmethod
    def assert_never(arg: object, /) -> Never:
        shown = repr(arg)
        if len(shown) > _SHOWN_AT_MOST:
            shown = shown[:_SHOWN_AT_MOST] + "..."
        raise mirrors.AssertionError(
            f"Expected code to be unreachable, but got: {shown}"
        )

    @staticmethod
    def reveal_type(obj: object, /) -> object:
        """Writes the value's class to standard error and answers the value."""
        sys.stdout.flush()
        print(f"Runtime type is {_kind(obj)!r}", file=sys.stderr)  # noqa: T201 — `typing`'s own report
        return obj

    # `typing`'s decorators, which hand back what they mark.
    overload = staticmethod(typing.overload)
    final = staticmethod(typing.final)
    override = staticmethod(typing.override)
    no_type_check = staticmethod(typing.no_type_check)
    disjoint_base = staticmethod(typing.disjoint_base)

    @staticmethod
    def dataclass_transform(
        *,
        eq_default: object = True,
        order_default: object = False,
        kw_only_default: object = False,
        frozen_default: object = False,
        field_specifiers: object = (),
        **kwargs: object,
    ) -> object:
        """A decorator that hands back what it marks, for a checker to read."""
        return typing.dataclass_transform(
            eq_default=_flag(eq_default),
            order_default=_flag(order_default),
            kw_only_default=_flag(kw_only_default),
            frozen_default=_flag(frozen_default),
            field_specifiers=tuple(field_specifiers),  # ty: ignore[invalid-argument-type]
            **kwargs,  # ty: ignore[invalid-argument-type] — `typing` takes any option
        )
