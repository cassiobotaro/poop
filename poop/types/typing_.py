"""`Typing`: Python's `typing` module, as a class with no instances (ADR 274).

An annotation is written as in Python (ADR 273), so the names inside one are
`typing`'s own: `Typing.Optional[int]` is `typing.Optional[int]` when
something, such as `dataclass`, evaluates the annotation, and nothing at all
until then. The functions a program calls at run time answer as Python's do:
`cast` and `assert_type` answer their value, `assert_never` raises, and the
decorators hand the function back.

`Generic` and `Protocol` are `typing`'s own, and `ClassTransformer` adds
`Object` beside them (ADR 275). `NamedTuple` and `TypedDict` are POOP's: a
class that extends `Typing.NamedTuple` is a `namedtuple`, and one that
extends `Typing.TypedDict` answers a POOP `dict` when it is called.

Left out: `get_type_hints`, `evaluate_forward_ref`, `get_origin`, `get_args`,
`get_overloads`, `clear_overloads`, `get_protocol_members`, `is_protocol`,
`is_typeddict` and `ForwardRef`, which read annotations back, as `inspect`
does (ADR 205).
"""

import annotationlib
import sys
import typing
from typing import Never, cast

from poop.types import mirrors
from poop.types._argument import a_collection, text_like
from poop.types._bases import refuse_none
from poop.types._bridge import to_python
from poop.types._descriptor import message
from poop.types._message import describe_operand
from poop.types._network import refuse_instances
from poop.types._raw import _faithful
from poop.types._unwrap import _unwrap_bool
from poop.types.boolean import false
from poop.types.meta import PoopMeta, _own_entry
from poop.types.named_tuple import named_tuple_class
from poop.types.object import Object


def _runtime_checkable(cls: type) -> type:
    """`cls`, whose members `is_instance` and `is_subclass` may ask for.

    `typing` tells a method member from another by reading it off the class,
    and a POOP class does not hand out what its instances answer.
    """
    typing.runtime_checkable(cls)
    checked = cast("typing.Any", cls)
    checked.__non_callable_proto_members__ = {
        name
        for name in checked.__protocol_attrs__
        if not (
            callable(entry := _own_entry(cls, name))
            or isinstance(entry, (classmethod, staticmethod, message))
        )
    }
    if not checked.__non_callable_proto_members__:
        # One with an attribute is never asked of a class.
        refuse_none(cls)
    return cls


# The names an annotation reads, held as `typing`'s own objects: they mean
# something only to what evaluates the annotation.
_ANNOTATION_NAMES = (
    "Generic",
    "Protocol",
    "runtime_checkable",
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
    "TypeAliasType",
    "NamedTuple",
    "TypedDict",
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


def _annotated(namespace: dict[str, object]) -> list[str]:
    """The names a class body annotates, in the order it wrote them."""
    if annotate := annotationlib.get_annotate_from_class_namespace(namespace):
        return list(
            annotationlib.call_annotate_function(
                annotate, annotationlib.Format.FORWARDREF
            )
        )
    return []


# What a `NamedTuple` body may not define, as Python refuses it.
_NAMED_TUPLE_OWN = frozenset({"__init__", "__slots__", "__getnewargs__"})


class _NamedTupleMeta(PoopMeta):
    """Builds a class that extends `Typing.NamedTuple` as a `namedtuple`."""

    def __new__(
        mcls,
        name: str,
        bases: tuple[type, ...],
        namespace: dict[str, object],
        /,
        **kwargs: object,
    ) -> PoopMeta:
        if bases == (Object,):
            return super().__new__(mcls, name, bases, namespace, **kwargs)
        if bases != (_NamedTupleBase,):
            raise mirrors.TypeError(
                "a NamedTuple class can only extend Typing.NamedTuple"
            )
        if own := sorted(_NAMED_TUPLE_OWN & namespace.keys()):
            raise mirrors.AttributeError(
                f"Cannot overwrite NamedTuple attribute {own[0]}"
            )
        fields = _annotated(namespace)
        defaulted: list[str] = []
        for field in fields:
            if field in namespace:
                defaulted.append(field)
            elif defaulted:
                raise mirrors.TypeError(
                    f"Non-default namedtuple field {field} cannot follow default "
                    f"field{'s' if len(defaulted) > 1 else ''} {', '.join(defaulted)}"
                )
        given = [cast("Object", namespace[f]) for f in defaulted]
        body = {k: v for k, v in namespace.items() if k not in fields}
        return named_tuple_class(name, fields, given, namespace=body)


class _NamedTupleBase(Object, metaclass=_NamedTupleMeta, name="NamedTuple"):
    """What `Typing.NamedTuple` stands for in a base list."""

    __slots__ = ()


class _TypedDictMeta(PoopMeta):
    """A class that extends `Typing.TypedDict`: called, it answers a `dict`."""

    def __new__(
        mcls,
        name: str,
        bases: tuple[type, ...],
        namespace: dict[str, object],
        /,
        **kwargs: object,
    ) -> PoopMeta:
        if bases != (Object,) and not all(
            isinstance(base, _TypedDictMeta) for base in bases
        ):
            raise mirrors.TypeError(
                "cannot inherit from both a TypedDict type and a non-TypedDict "
                "base class"
            )
        return super().__new__(mcls, name, bases, namespace, **kwargs)

    def __call__(cls, /, *args: object, **kwargs: object) -> object:
        from poop.transformers.dict import _poop_dict_from  # noqa: PLC0415 — the transformers import this module

        return _poop_dict_from(*args, **kwargs)  # ty: ignore[invalid-argument-type] — a program's own values

    def __instancecheck__(cls, instance: object) -> bool:
        raise mirrors.TypeError("TypedDict does not support instance and class checks")

    def __subclasscheck__(cls, subclass: type) -> bool:
        raise mirrors.TypeError("TypedDict does not support instance and class checks")


class _TypedDictBase(Object, metaclass=_TypedDictMeta, name="TypedDict"):
    """What `Typing.TypedDict` stands for in a base list."""

    __slots__ = ()


class _ClassForm:
    """`NamedTuple` or `TypedDict`: a base in a class statement, or a call."""

    __slots__ = ("_base", "_build", "_name")

    def __init__(
        self, name: str, base: type, build: typing.Callable[..., type]
    ) -> None:
        self._name = name
        self._base = base
        self._build = build

    def __mro_entries__(self, bases: tuple[object, ...]) -> tuple[type, ...]:
        return (self._base,)

    def __call__(self, /, *args: object, **kwargs: object) -> type:
        return self._build(*args, **kwargs)

    def __repr__(self) -> str:
        return f"typing.{self._name}"


def _named_tuple(typename: object, fields: object = (), /) -> type:
    """`Typing.NamedTuple("Point", [("x", int), ("y", int)])`."""
    name = text_like(typename, "NamedTuple", "a str type name", (str,))
    names = [
        text_like(
            next(iter(a_collection(pair, "NamedTuple")), None),
            "NamedTuple",
            "a str field name",
            (str,),
        )
        for pair in a_collection(fields, "NamedTuple")
    ]
    return named_tuple_class(name, names, [])


def _typed_dict(
    typename: object, fields: object = None, /, *, total: object = True
) -> type:
    """`Typing.TypedDict("Movie", {"title": str})`: `total` is for a checker."""
    del fields
    _unwrap_bool(total, True)
    name = text_like(typename, "TypedDict", "a str type name", (str,))
    return _TypedDictMeta(
        name, (_TypedDictBase,), {"__module__": "__main__", "__qualname__": name}
    )


_NAMED_TUPLE = _ClassForm("NamedTuple", _NamedTupleBase, _named_tuple)
_TYPED_DICT = _ClassForm("TypedDict", _TypedDictBase, _typed_dict)


def _flag(value: object) -> bool:
    return bool(to_python(value))


class Typing(Object, name="Typing"):
    """Python's `typing` module, as a class with no instances."""

    __slots__ = ()

    locals().update({name: getattr(typing, name) for name in _ANNOTATION_NAMES})
    # A function, which a class would otherwise bind to an instance.
    runtime_checkable = staticmethod(_runtime_checkable)
    # A base in a class statement, through `__mro_entries__`, or a call.
    NamedTuple = _NAMED_TUPLE
    TypedDict = _TYPED_DICT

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
    def TypeAliasType(
        name: object, value: object, /, *, type_params: object = ()
    ) -> object:
        params = tuple(a_collection(type_params, "TypeAliasType"))
        return typing.TypeAliasType(  # ty: ignore[invalid-type-alias-type] — a program's own alias
            _name(name, "TypeAliasType"),
            value,  # ty: ignore[invalid-type-form] — any value a program aliases
            type_params=params,  # ty: ignore[invalid-argument-type] — checked by `typing`
        )

    @staticmethod
    def NewType(name: object, tp: object, /) -> object:
        """A callable that answers what it is handed, named for a checker."""
        made: typing.Any = typing.NewType(_name(name, "NewType"), tp)  # ty: ignore[invalid-newtype] — a program's own name
        # Python names it for the module that calls, which is this file.
        made.__module__ = "__main__"
        return made

    @staticmethod
    def cast(typ: object, val: object) -> object:  # noqa: ARG004 — `typ` is for a checker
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
