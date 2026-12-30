"""`dataclass`, `field`, `KW_ONLY`, `InitVar` and `Dataclasses`: Python's `dataclasses`.

A dataclass is declared the way a Python program declares one, with the
decorator over the class
(`doc/adr/0125-dataclass-is-the-one-decorator-a-class-takes.md`):

    @dataclass(order=True)
    class Point(Object):
        x: int
        y: int = 0

The four names a class body uses are injected, as `enum`'s are (ADR 103). The
module's functions, `fields`, `asdict`, `astuple`, `replace`, `is_dataclass`
and `make_dataclass`, are messages of `Dataclasses`, as `math`'s are of `Math`
(ADR 94), and so are its `Field`, `MISSING` and `FrozenInstanceError`.

`dataclasses` writes the methods it generates after `PoopMeta` has built the
class, so `PoopMeta` never sees them. `dataclass` adapts them here instead: a
generated comparison answers a POOP `bool`, and an instance's `__str__` is its
`__repr__`, since `Object.__str__` would otherwise answer `<Point>`
where Python falls back to the `repr`.
"""

import annotationlib
import dataclasses
import inspect
from functools import wraps
from types import FunctionType
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_text
from poop.types._bridge import to_poop
from poop.types._cloak import cloak_callable
from poop.types._descriptor import message
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._sentinel import MISSING as _ABSENT
from poop.types._taken import walked
from poop.types._unequal import generated, unequal
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.copy_ import Copy
from poop.types.default_dict import DefaultDict
from poop.types.dict import Dict
from poop.types.error import held_by
from poop.types.exceptions import module_mirror
from poop.types.frozen_dict import FrozenDict
from poop.types.list import List
from poop.types.mapping_proxy import MappingProxy, entries_of
from poop.types.meta import class_side_answers
from poop.types.named_tuple import _NamedTuple
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.exceptions import Mirror


# The class's own spelling, `Dataclasses.FrozenInstanceError`, as
# `Json.JSONDecodeError` is reached: an `AttributeError`, so
# `except_(AttributeError, …)` catches it, as `except AttributeError` does.
FrozenInstanceError: type[Mirror] = module_mirror(
    dataclasses.FrozenInstanceError, "AttributeError"
)

# The options `dataclass` and `field` take as flags. Each arrives as a POOP
# `bool`, which `dataclasses` would keep and later test with `is True`.
_CLASS_FLAGS = (
    "init",
    "repr",
    "eq",
    "order",
    "unsafe_hash",
    "frozen",
    "match_args",
    "kw_only",
    "slots",
    "weakref_slot",
)
_FIELD_FLAGS = ("init", "repr", "compare", "kw_only")


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _flag(value: object) -> bool:
    return bool(value)


def _answering_a_boolean(method: Callable[..., object]) -> Callable[..., object]:
    """A generated comparison, answering a POOP `bool`.

    `dataclasses` compares the field tuples, which answers a native `bool`:
    `(a == b).print()` would be told `'bool' object has no attribute 'print'`.
    """

    @wraps(method)
    def compare(self: object, other: object) -> object:
        answer = method(self, other)
        return answer if answer is NotImplemented else to_boolean(answer)

    return compare


def _answering_equality(method: Callable[..., object]) -> Callable[..., object]:
    """A generated `__eq__`, which compares two objects of its own class.

    `dataclasses` declines every other operand. Two dataclasses each decline
    the other, and Python then answers `False` itself, a native no message
    reaches (`doc/adr/0297-two-dataclasses-of-different-classes-are-unequal-in-poop-s-false.md`).
    """

    @wraps(method)
    def compare(self: object, other: object) -> object:
        answer = method(self, other)
        return unequal(other) if answer is NotImplemented else to_boolean(answer)

    return generated(compare)


# The comparisons `dataclasses` generates, each with what makes it answer in POOP.
_COMPARISONS = {
    "__eq__": _answering_equality,
    "__lt__": _answering_a_boolean,
    "__le__": _answering_a_boolean,
    "__gt__": _answering_a_boolean,
    "__ge__": _answering_a_boolean,
}


def _refusing_as_poop(method: Callable[..., object]) -> Callable[..., object]:
    """A frozen class's `__setattr__` or `__delattr__`, raising the mirror."""

    @wraps(method)
    def refuse(self: object, *args: object) -> object:
        try:
            return method(self, *args)
        except dataclasses.FrozenInstanceError as exc:
            reraise_programs_own(exc)
            raise FrozenInstanceError(str(exc)) from None

    return refuse


def _replace(self: object, /, **changes: object) -> object:
    """`p.replace(x=3)`: Python 3.13's `__replace__`, sent as a message (ADR 13)."""
    return Dataclasses.replace(self, **changes)


def _shown(self: object) -> str:
    """A dataclass's `__str__`: the `repr` of the class it is sent to.

    What Python's `object.__str__` does, so a class that extends a dataclass
    shows its own `repr`, with the fields it adds, and not its base's.
    """
    return repr(self)


def _library_str(cls: type) -> bool:
    """Whether `str` of an instance would answer `Object`'s `<Point>`.

    True unless a program's class in the MRO, this one or a base, defines
    `__str__` itself.
    """
    for klass in cls.__mro__:
        if "__str__" in vars(klass):
            return klass.__module__ != "__main__"
    return True  # pragma: no cover — `object`, last in every MRO, defines `__str__`


def _set(cls: type, name: str, value: object) -> None:
    # `PoopMeta` refuses a rebind of its class-side messages; these are
    # entries of the class's own dict, written as `dataclasses` writes them.
    type.__setattr__(cls, name, value)


def _adapt(cls: type, before: dict[str, object]) -> type:
    """`cls`, with the methods `dataclasses` wrote answering in POOP."""
    own = vars(cls)
    for name, answering in _COMPARISONS.items():
        method = own.get(name)
        if isinstance(method, FunctionType) and before.get(name) is not method:
            _set(cls, name, answering(method))
    for name in ("__setattr__", "__delattr__"):
        method = own.get(name)
        if isinstance(method, FunctionType) and before.get(name) is not method:
            _set(cls, name, _refusing_as_poop(method))
    repr_written = "__repr__" in own and before.get("__repr__") is not own["__repr__"]
    if repr_written and _library_str(cls):
        _set(cls, "__str__", _shown)
    if "replace" not in own:
        _set(cls, "replace", message(cast("Any", _replace)))
    return cls


def _spell_out(cls: type) -> None:
    """Give each field named as a class-side message the `field()` it stands for.

    `dataclasses` reads a field's default off the class, where `name`, `hash`
    and the rest answer the class side: `name: str` with no default took that
    block for one. A bare `field()` says there is none, and `dataclasses` takes
    it off the class again.
    """
    for name in annotationlib.get_annotations(
        cls, format=annotationlib.Format.FORWARDREF
    ):
        if class_side_answers(cls, name):
            _set(cls, name, dataclasses.field())


def _point_super_at(built: type, written: type) -> None:
    """Give `super()` in `built`'s methods the class `slots=True` built over `written`.

    `dataclasses` does it for the functions of a class body, and a public
    method of POOP's is a `message` holding one.
    """
    for member in vars(built).values():
        if not isinstance(member, message):
            continue
        method = inspect.unwrap(member.__func__)
        if not isinstance(method, FunctionType) or method.__closure__ is None:
            continue
        held = zip(method.__code__.co_freevars, method.__closure__, strict=True)
        for name, cell in held:
            if name == "__class__" and cell.cell_contents is written:
                cell.cell_contents = built


def _decorate(cls: object, options: dict[str, object]) -> type:
    if not isinstance(cls, type) or not issubclass(cls, Object):
        raise mirrors.TypeError(f"@dataclass decorates a class, got {_kind(cls)}")
    _spell_out(cls)
    before = dict(vars(cls))
    flags = {name: _flag(value) for name, value in options.items()}
    try:
        built = dataclasses.dataclass(cls, **cast("Any", flags))
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None
    if built is not cls:
        _point_super_at(built, cls)
    return _adapt(built, before)


def dataclass(  # noqa: PLR0913 — `dataclasses.dataclass`'s own options
    cls: object = _ABSENT,
    /,
    *,
    init: object = True,
    repr: object = True,  # noqa: A002 — `dataclasses`' own parameter name
    eq: object = True,
    order: object = False,
    unsafe_hash: object = False,
    frozen: object = False,
    match_args: object = True,
    kw_only: object = False,
    slots: object = False,
    weakref_slot: object = False,
) -> Any:  # noqa: ANN401 — the class, or the decorator that builds it
    """`@dataclass` and `@dataclass(frozen=True, …)`, as in Python."""
    options: dict[str, object] = {
        "init": init,
        "repr": repr,
        "eq": eq,
        "order": order,
        "unsafe_hash": unsafe_hash,
        "frozen": frozen,
        "match_args": match_args,
        "kw_only": kw_only,
        "slots": slots,
        "weakref_slot": weakref_slot,
    }
    if cls is _ABSENT:
        return lambda klass: _decorate(klass, options)
    return _decorate(cls, options)


cloak_callable(dataclass, "dataclass")


def field(  # noqa: PLR0913 — `dataclasses.field`'s own options
    *,
    default: object = dataclasses.MISSING,
    default_factory: object = dataclasses.MISSING,
    init: object = True,
    repr: object = True,  # noqa: A002 — `dataclasses`' own parameter name
    hash: object = None,  # noqa: A002 — as `repr`
    compare: object = True,
    metadata: object = None,
    kw_only: object = dataclasses.MISSING,
    doc: object = None,
) -> Any:  # noqa: ANN401 — `dataclasses.Field`, read by the class body only
    """`field(default_factory=list, repr=False)`: one field's options."""
    flags = {
        "init": init,
        "repr": repr,
        "compare": compare,
    }
    options: dict[str, object] = {name: _flag(value) for name, value in flags.items()}
    if kw_only is not dataclasses.MISSING:
        options["kw_only"] = _flag(kw_only)
    if (
        default is not dataclasses.MISSING
        and default_factory is not dataclasses.MISSING
    ):
        raise mirrors.ValueError("cannot specify both default and default_factory")
    if default_factory is not dataclasses.MISSING and not callable(default_factory):
        raise mirrors.TypeError(
            f"field expects default_factory to be a class or a block, "
            f"got {_kind(default_factory)}"
        )
    entries = None if _is_absent(metadata) else entries_of(metadata)
    if entries is None and not _is_absent(metadata):
        raise mirrors.TypeError(
            f"field expects metadata to be a dict, got {_kind(metadata)}"
        )
    return dataclasses.field(
        default=default,
        default_factory=cast("Any", default_factory),
        hash=None if _is_absent(hash) else _flag(hash),
        metadata=entries,
        doc=None if _is_absent(doc) else a_text(doc, "field", "doc", ""),
        **cast("Any", options),
    )


cloak_callable(field, "field")


_dataclass = dataclass
_field = field

KW_ONLY = dataclasses.KW_ONLY
InitVar = dataclasses.InitVar


@final
class _MissingType(Object, name="MISSING"):
    """`dataclasses.MISSING`: the default of a field that has none."""

    __slots__ = ()

    def __str__(self) -> str:
        return "MISSING"

    __repr__ = __str__


MISSING = _MissingType()


def _poop(value: object) -> object:
    """A `Field`'s entry as a program reads it: POOP, `MISSING` for none."""
    if value is dataclasses.MISSING:
        return MISSING
    if value is None:
        return none
    if isinstance(value, (bool, int, str)):
        return to_poop(value)
    return value


@final
class Field(Object, name="Field"):
    """One field of a dataclass, as `Dataclasses.fields` answers it.

    Its entries are attributes, as `dataclasses.Field`'s are (ADR 114).
    """

    __slots__ = ("_field",)

    def __init__(self, native: dataclasses.Field[object]) -> None:
        self._field = native

    def __str__(self) -> str:
        return repr(self._field)

    __repr__ = __str__

    @property
    def name(self) -> Str:
        return Str(self._field.name)

    @property
    def type(self) -> object:
        return _poop(self._field.type)

    @property
    def default(self) -> object:
        return _poop(self._field.default)

    @property
    def default_factory(self) -> object:
        return _poop(self._field.default_factory)

    @property
    def init(self) -> Boolean:
        return to_boolean(self._field.init)

    @property
    def repr(self) -> Boolean:  # ty: ignore[incompatible-property-override] — `Field.repr` is `dataclasses`' attribute
        return to_boolean(self._field.repr)

    @property
    def hash(self) -> object:  # ty: ignore[incompatible-property-override] — as `repr`
        return _poop(self._field.hash)

    @property
    def compare(self) -> Boolean:
        return to_boolean(self._field.compare)

    @property
    def metadata(self) -> FrozenDict | MappingProxy:
        entries = self._field.metadata
        if isinstance(entries, frozendict):
            return FrozenDict._wrapping(entries)
        return MappingProxy(Dict._wrapping(dict(entries)))

    @property
    def kw_only(self) -> object:
        return _poop(self._field.kw_only)

    @property
    def doc(self) -> object:
        return _poop(self._field.doc)


def _a_dataclass(value: object, selector: str) -> object:
    """`value` if it is a dataclass instance, or POOP's refusal."""
    held = held_by(value)
    if dataclasses.is_dataclass(held) and not isinstance(held, type):
        return held
    raise mirrors.TypeError(
        f"#{selector} expects a dataclass instance, got {_kind(value)}"
    )


def _as_dict(value: object, factory: Callable[..., object] | None) -> object:
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        pairs = [
            (Str(f.name), _as_dict(getattr(value, f.name), factory))
            for f in dataclasses.fields(value)
        ]
        if factory is None:
            return Dict._wrapping(cast("dict[Object, Object]", dict(pairs)))
        return factory(List(*(Tuple(key, cast("Object", item)) for key, item in pairs)))
    return _copied(value, lambda item: _as_dict(item, factory))


def _as_tuple(value: object, factory: Callable[..., object] | None) -> object:
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        items = [
            _as_tuple(getattr(value, f.name), factory)
            for f in dataclasses.fields(value)
        ]
        if factory is None:
            return Tuple(*cast("list[Object]", items))
        return factory(List(*cast("list[Object]", items)))
    return _copied(value, lambda item: _as_tuple(item, factory))


def _copied(value: object, convert: Callable[[object], object]) -> object:
    """A collection rebuilt with `convert` applied, as `asdict` does.

    Each keeps its class, which is built the way Python builds it: from its
    fields for a named tuple, from its factory for a `defaultdict`, and from
    one iterable for any other subclass. What is no collection of these is
    copied deep, so the answer shares nothing with the dataclass.
    """
    kind: Callable[..., Any] = type(value)
    if isinstance(value, (List, Tuple)):
        items = cast("list[Object]", [convert(item) for item in value._items])
        if kind in (List, Tuple) or isinstance(value, _NamedTuple):
            return kind(*items)
        return kind(List(*items))
    if isinstance(value, (Dict, FrozenDict)):
        return _copied_mapping(value, convert)
    return Copy.deepcopy(value)


def _copied_mapping(
    value: Dict | FrozenDict, convert: Callable[[object], object]
) -> object:
    kind: Any = type(value)
    entries = cast(
        "dict[Object, Object]",
        {convert(key): convert(item) for key, item in value._data.items()},
    )
    if kind is Dict:
        return Dict._wrapping(entries)
    if kind is FrozenDict:
        return FrozenDict._wrapping(cast("dict[Object, Object]", frozendict(entries)))
    if isinstance(value, DefaultDict):
        made = kind(value.default_factory)
        made.update(Dict._wrapping(entries))
        return made
    return kind(List(*(Tuple(*entry) for entry in entries.items())))


def _a_factory(value: object, selector: str) -> Callable[..., object] | None:
    if _is_absent(value):
        return None
    if callable(value):
        return value
    raise mirrors.TypeError(
        f"#{selector} expects its factory to be a class or a block, got {_kind(value)}"
    )


def _field_spec(entry: object) -> object:
    """One entry of `make_dataclass`'s `fields`, as `dataclasses` reads it."""
    if isinstance(entry, Str):
        return str(entry)
    if isinstance(entry, Tuple) and len(entry._items) in {2, 3}:
        name, *rest = entry._items
        if isinstance(name, Str):
            return (str(name), *rest)
    raise mirrors.TypeError(
        "#make_dataclass expects each field as a name, a (name, type) "
        f"or a (name, type, field) tuple, got {_kind(entry)}"
    )


def _namespace(value: object) -> dict[str, Any] | None:
    """What `make_dataclass` writes in the class body beside its fields."""
    if _is_absent(value):
        return None
    entries = entries_of(value)
    if entries is None or not all(isinstance(name, Str) for name in entries):
        raise mirrors.TypeError(
            f"#make_dataclass expects namespace as a dict of names, got {_kind(value)}"
        )
    return {str(name): entry for name, entry in entries.items()}


@final
class Dataclasses(Object, name="Dataclasses"):
    """Python's `dataclasses`, as a class: `Dataclasses.asdict(point)`.

    Every name in Python 3.15's `dataclasses.__all__`.
    `tests/test_types/test_dataclasses.py` holds the class to it, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Dataclasses has no instances — send its functions to the class, "
            "as in Dataclasses.asdict(point)"
        )

    # The injected `dataclass` and `field` again, as Python's module holds
    # them; each is its own function, so `cloak` names it after this class.
    @staticmethod
    def dataclass(klass: object = _ABSENT, /, **options: object) -> Any:  # noqa: ANN401 — as `dataclass`
        return _dataclass(klass, **cast("Any", options))

    @staticmethod
    def field(**options: object) -> Any:  # noqa: ANN401 — as `field`
        return _field(**cast("Any", options))

    Field = Field
    FrozenInstanceError = FrozenInstanceError
    InitVar = InitVar
    KW_ONLY = KW_ONLY
    MISSING = MISSING

    @staticmethod
    def fields(class_or_instance: object) -> Tuple:
        """The fields of a dataclass or of one of its instances, in order."""
        held = held_by(class_or_instance)
        if not dataclasses.is_dataclass(held):
            raise mirrors.TypeError(
                "#fields expects a dataclass or a dataclass instance, "
                f"got {_kind(class_or_instance)}"
            )
        return Tuple(*(Field(f) for f in dataclasses.fields(held)))

    @staticmethod
    def asdict(obj: object, *, dict_factory: object = None) -> object:
        """The instance as a `dict` of its fields, nested dataclasses included."""
        return _as_dict(_a_dataclass(obj, "asdict"), _a_factory(dict_factory, "asdict"))

    @staticmethod
    def astuple(obj: object, *, tuple_factory: object = None) -> object:
        """The instance as a `tuple` of its fields, nested dataclasses included."""
        return _as_tuple(
            _a_dataclass(obj, "astuple"), _a_factory(tuple_factory, "astuple")
        )

    @staticmethod
    def replace(obj: object, /, **changes: object) -> object:
        """A copy of the instance with the fields named changed."""
        held = _a_dataclass(obj, "replace")
        try:
            return dataclasses.replace(cast("Any", held), **changes)
        except TypeError as exc:
            reraise_programs_own(exc)
            raise mirrors.TypeError(str(exc)) from None
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrored_value_error(exc) from None

    @staticmethod
    def is_dataclass(obj: object) -> Boolean:
        """Whether `obj` is a dataclass or an instance of one."""
        return to_boolean(dataclasses.is_dataclass(held_by(obj)))

    @staticmethod
    def make_dataclass(
        cls_name: object,
        fields: object,
        *,
        bases: object = None,
        namespace: object = None,
        **options: object,
    ) -> type:
        """A dataclass built from a name and its fields, as a class body would."""
        name = a_text(cls_name, "make_dataclass", "cls_name", "")
        given = walked(fields)
        if given is None:
            raise mirrors.TypeError(
                f"#make_dataclass expects its fields as a list, got {_kind(fields)}"
            )
        if _is_absent(bases):
            parents: tuple[type, ...] = (Object,)
        elif isinstance(bases, Tuple) and all(
            isinstance(base, type) for base in bases._items
        ):
            parents = cast("tuple[type, ...]", tuple(bases._items))
        else:
            raise mirrors.TypeError(
                f"#make_dataclass expects bases as a tuple of classes, got {_kind(bases)}"
            )
        unknown = set(options) - set(_CLASS_FLAGS)
        if unknown:
            raise mirrors.TypeError(
                f"#make_dataclass got an unexpected keyword argument '{min(unknown)}'"
            )
        specs = [_field_spec(entry) for entry in given]
        try:
            built = dataclasses.make_dataclass(
                name,
                cast("Any", specs),
                bases=parents,
                namespace=_namespace(namespace),
                module="__main__",
                decorator=lambda cls, **flags: _decorate(cls, {**flags, **options}),
            )
        except TypeError as exc:
            reraise_programs_own(exc)
            raise mirrors.TypeError(str(exc)) from None
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrored_value_error(exc) from None
        return built
