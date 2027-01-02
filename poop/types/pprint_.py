"""`Pprint`, the injected class that mirrors Python's `pprint` module.

Built as `Textwrap` is
(`doc/adr/0135-pprint-is-an-injected-class-mirroring-the-pprint-module.md`):
its functions are messages of the class, under `pprint`'s names and with
`pprint`'s parameters, and its class, `PrettyPrinter`, is an attribute.

POOP's values do not subclass the natives, so `pprint` would show every one
of them as an opaque object. Each call therefore hands `pprint` the natives
behind the program's values, built by `_native`: a container as the native
container, with the same sharing and the same cycles, a number, a text or
`None` as itself, and anything else as the POOP object it is, which `pprint`
shows through its POOP `repr`. What a program sees is what `x.repr()` shows,
laid out over lines.
"""

import collections
import dataclasses
import fractions
import pprint
import re
import types
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
from poop.types._hooked import hooked, past
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._unwrap import _is_absent, as_flag
from poop.types.boolean import Boolean, to_boolean
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.chain_map import ChainMap
from poop.types.complex import Complex
from poop.types.counter import Counter
from poop.types.decimal_ import Decimal
from poop.types.default_dict import DefaultDict
from poop.types.deque import Deque
from poop.types.dict import Dict
from poop.types.dict_items import DictItems
from poop.types.dict_keys import DictKeys
from poop.types.dict_values import DictValues
from poop.types.float import Float
from poop.types.fraction import Fraction
from poop.types.frozen_dict import FrozenDict
from poop.types.frozen_set import FrozenSet
from poop.types.int import Int
from poop.types.list import List
from poop.types.mapping_proxy import MappingProxy
from poop.types.none import NoneClass, none
from poop.types.object import Object
from poop.types.ordered_dict import OrderedDict
from poop.types.set import Set
from poop.types.simple_namespace import SimpleNamespace
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    type Flag = Boolean | bool


def _native(value: object, memo: dict[int, object]) -> object:
    """The native `pprint` lays out for `value`.

    `memo` maps a container already crossed to its native, so a list that
    holds itself crosses as a list that holds itself, which `pprint` shows as
    `<Recursion on list …>` and `isrecursive` answers for. A tuple, a set or a
    frozen mapping cannot hold itself without a list or a dict on the way, so
    only `List` and `Dict` are entered in the memo before their elements.
    """
    return value if _writes_its_own_repr(value) else _crossing(value, memo)


def _crossing(value: object, memo: dict[int, object]) -> object:
    match value:
        case NoneClass():
            return None
        case Boolean():
            return bool(value)
        case ByteArray():
            return _named_as(bytearray, value, ByteArray)(value._value)
        case Int() | Float() | Complex() | Decimal() | Str() | Bytes():
            return value._value
        case List() | Dict() | Tuple() | Set() | FrozenSet() | FrozenDict():
            return _container(value, memo)
        case _:
            return _held(value, memo)


def _held(value: object, memo: dict[int, object]) -> object:
    """What is shown by its class's name or by what it holds: a view, a dataclass."""
    match value:
        case Fraction():
            return _named_as(fractions.Fraction, value, Fraction)(value._value)
        case Deque() | ChainMap():
            return _collection(value, memo)
        case MappingProxy():
            held = _native(value._dict, memo)
            return types.MappingProxyType(held) if isinstance(held, Mapping) else value
        case DictKeys() | DictValues() | DictItems():
            return _view(value, memo)
        case SimpleNamespace():
            return _namespace(value, memo)
        case _:
            return _dataclass(value, memo) if _lays_out(value) else value


def _collection(value: Deque | ChainMap, memo: dict[int, object]) -> object:
    """A `deque` or a `ChainMap`, entered in the memo before what it holds."""
    if id(value) in memo:
        return memo[id(value)]
    if isinstance(value, Deque):
        kind = _named_as(collections.deque, value, Deque)
        items = memo[id(value)] = kind(maxlen=value._items.maxlen)
        items.extend(_native(item, memo) for item in value._items)
        return items
    chain = memo[id(value)] = _named_as(collections.ChainMap, value, ChainMap)()
    chain.maps = [cast("dict[Any, Any]", _native(each, memo)) for each in value.maps]
    return chain


def _namespace(value: SimpleNamespace, memo: dict[int, object]) -> object:
    if id(value) in memo:
        return memo[id(value)]
    twin = memo[id(value)] = _named_as(types.SimpleNamespace, value, SimpleNamespace)()
    vars(twin).update({name: _native(held, memo) for name, held in vars(value).items()})
    return twin


def _view(value: DictKeys | DictValues | DictItems, memo: dict[int, object]) -> object:
    held = _native(value._dict, memo)
    if not isinstance(held, Mapping):
        return value
    if isinstance(value, DictKeys):
        return held.keys()
    return held.values() if isinstance(value, DictValues) else held.items()


def _lays_out(value: object) -> bool:
    """Whether `pprint` lays `value` out field by field, as a dataclass.

    One that shows itself another way is left to its own `repr`, as in Python.
    """
    if not dataclasses.is_dataclass(value) or isinstance(value, type):
        return False
    generated = getattr(type(value).__repr__, "__wrapped__", None)
    return "__create_fn__" in getattr(generated, "__qualname__", "")


def _dataclass(value: Any, memo: dict[int, object]) -> object:  # noqa: ANN401 — an instance of a program's dataclass
    """An instance of the same class whose fields hold the natives."""
    if id(value) in memo:
        return memo[id(value)]
    twin = memo[id(value)] = object.__new__(type(value))
    for each in dataclasses.fields(value):
        if hasattr(value, each.name):
            held = _native(getattr(value, each.name), memo)
            object.__setattr__(twin, each.name, held)
    return twin


# The types `_native` crosses, each before what it extends.
_CROSSED = (
    Counter,
    OrderedDict,
    DefaultDict,
    Dict,
    List,
    Tuple,
    Set,
    FrozenSet,
    FrozenDict,
    Int,
    Float,
    Complex,
    Decimal,
    Fraction,
    Str,
    Bytes,
    ByteArray,
    Deque,
    ChainMap,
    MappingProxy,
    SimpleNamespace,
    DictKeys,
    DictValues,
    DictItems,
)


def _repr_of(cls: type) -> object:
    """The function that answers `repr` for `cls`: `Object`'s asks `__str__`."""
    written = cls.__repr__
    return cls.__str__ if written is Object.__repr__ else written


def _writes_its_own_repr(value: object) -> bool:
    """Whether `value` is of a crossed type and shows itself another way.

    An enum's member, a named tuple, a program's class with a `__repr__`:
    `pprint` lays none of them out, and shows the text each answers.
    """
    kind = type(value)
    crossed = next((each for each in _CROSSED if isinstance(value, each)), kind)
    return _repr_of(kind) is not _repr_of(crossed)


def _named_as[T: type](native: T, value: object, crossed: type) -> T:
    """`native`, or a subclass of it named as the program's subclass is.

    Python's `repr` of these types writes the name of the class.
    """
    kind = type(value)
    if kind is crossed:
        return native
    return cast("T", type(kind.__name__, (native,), {}))


def _container(
    value: List | Dict | Tuple | Set | FrozenSet | FrozenDict, memo: dict[int, object]
) -> object:
    if id(value) in memo:
        return memo[id(value)]
    match value:
        case List():
            items: list[object] = []
            memo[id(value)] = items
            items.extend(_native(item, memo) for item in value._items)
            return items
        case Dict():
            entries = _empty_entries(value)
            memo[id(value)] = entries
            for k, v in value._data.items():
                entries[_native(k, memo)] = _native(v, memo)
            return entries
        case Tuple():
            native: object = tuple(_native(item, memo) for item in value._items)
        case Set():
            native = _named_as(set, value, Set)(
                [_native(item, memo) for item in value._data]
            )
        case FrozenSet():
            native = _named_as(frozenset, value, FrozenSet)(
                [_native(item, memo) for item in value._data]
            )
        case FrozenDict():  # pragma: no branch — _native sends only these six kinds
            native = _named_as(frozendict, value, FrozenDict)(
                {_native(k, memo): _native(v, memo) for k, v in value._data.items()}
            )
    memo[id(value)] = native
    return native


def _empty_entries(value: Dict) -> dict[Any, Any]:
    """An empty native of the kind of `dict` that `value` is."""
    if isinstance(value, Counter):
        return _named_as(collections.Counter, value, Counter)()
    if isinstance(value, OrderedDict):
        return _named_as(collections.OrderedDict, value, OrderedDict)()
    if isinstance(value, DefaultDict):
        kind = _named_as(collections.defaultdict, value, DefaultDict)
        return kind(value._native().default_factory)
    return {}


def _crossed(value: object) -> object:
    return _native(value, {})


# `pprint` shows a container met again inside itself as `<Recursion on list
# with id=140…>`, an address POOP never shows a program; `x.repr()` shows the
# ellipsis CPython's own `repr` prints, and so does `Pprint`.
_RECURSION = re.compile(r"<Recursion on (\w+) with id=\d+>")
_ELLIPSIS = {"list": "[...]", "dict": "{...}"}


def _shown(text: str) -> Str:
    return Str(_RECURSION.sub(lambda found: _ELLIPSIS.get(found[1], "..."), text))


def _flag(value: object, selector: str, role: str) -> bool:
    # CPython takes any value as a truth value; POOP has no truthiness.
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def _stream(value: object, selector: str) -> None:
    # A program's only channel out is the console (`x.print()`), so `pprint`
    # prints there, and `stream` can only be absent.
    if not _is_absent(value):
        raise mirrors.TypeError(
            f"#{selector}'s stream must be none, got {article(type(value).__name__)}"
            " — it prints to the console, as print does"
        )


def _printer(  # noqa: PLR0913 — PrettyPrinter's own settings
    kind: type[pprint.PrettyPrinter],
    selector: str,
    indent: object,
    width: object,
    depth: object,
    *,
    compact: object,
    expand: object,
    sort_dicts: object,
    underscore_numbers: object,
) -> pprint.PrettyPrinter:
    """A native printer with every setting guarded in POOP's words.

    CPython's own refusal of a value, `indent must be >= 0`, names no
    message, so it is prefixed with the one the program sent.
    """
    try:
        return kind(
            indent=an_int(indent, selector, "indent"),
            width=an_int(width, selector, "width"),
            depth=an_int(depth, selector, "depth", None),
            compact=_flag(compact, selector, "compact"),
            expand=_flag(expand, selector, "expand"),
            sort_dicts=_flag(sort_dicts, selector, "sort_dicts"),
            underscore_numbers=_flag(
                underscore_numbers, selector, "underscore_numbers"
            ),
        )
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrors.ValueError(f"#{selector}'s {exc}") from None


def _format(poop: Any, value: object, context: Any, *levels: object) -> object:  # noqa: ANN401 — a printer, and `pprint`'s own mapping
    """The hook of `format`, whose `context` is the mapping `pprint` marks in."""
    marks = Dict._wrapping(context)
    return to_python(poop.format(to_poop(value), marks, *map(to_poop, levels)))


# `pprint` asks for the text of each object, and `format` is what it asks.
_HOOKS = {"format": _format}


@final
class PrettyPrinter(Object, name="PrettyPrinter"):
    """A printer with its settings fixed: `Pprint.PrettyPrinter(width=40)`.

    `pformat`, `pprint`, `isreadable` and `isrecursive` are its messages, and
    `format` the one a subclass overrides to change how each object is shown.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    # `pprint` names the message in this class.
    _native: Any

    def __init__(  # noqa: PLR0913 — PrettyPrinter's own parameters
        self,
        indent: object = 1,
        width: object = 80,
        depth: object = None,
        stream: object = None,
        *,
        compact: Flag = False,
        expand: Flag = False,
        sort_dicts: Flag = True,
        underscore_numbers: Flag = False,
    ) -> None:
        _stream(stream, "PrettyPrinter")
        self._native = _printer(
            hooked(pprint.PrettyPrinter, self, _HOOKS),
            "PrettyPrinter",
            indent,
            width,
            depth,
            compact=compact,
            expand=expand,
            sort_dicts=sort_dicts,
            underscore_numbers=underscore_numbers,
        )

    def pformat(self, object: object) -> Str:  # noqa: A002 — pprint's name
        return _shown(past(self._native).pformat(_crossed(object)))

    def pprint(self, object: object) -> NoneClass:  # noqa: A002 — pprint's name
        # The native printer keeps the `sys.stdout` it was built with; the
        # console of the call is the one a program prints to.
        print(_shown(past(self._native).pformat(_crossed(object))))  # noqa: T201
        return none

    def format(
        self,
        object: object,  # noqa: A002 — pprint's name
        context: Dict,
        maxlevels: Int | NoneClass,
        level: Int,
    ) -> Tuple:
        """The text of one object, whether it reads back, and whether it recurs."""
        text, readable, recursive = past(self._native).format(
            _crossed(object),
            cast("dict[int, int]", context._data),
            an_int(maxlevels, "format", "maxlevels", None),
            an_int(level, "format", "level"),
        )
        return Tuple(_shown(text), to_boolean(readable), to_boolean(recursive))

    def isreadable(self, object: object) -> Boolean:  # noqa: A002 — pprint's name
        return to_boolean(past(self._native).isreadable(_crossed(object)))

    def isrecursive(self, object: object) -> Boolean:  # noqa: A002 — pprint's name
        return to_boolean(past(self._native).isrecursive(_crossed(object)))


@final
class Pprint(Object, name="Pprint"):
    """Python's `pprint`, as a class: `Pprint.pprint(data, width=40)`.

    Every name in Python 3.15's `pprint.__all__`.
    `tests/test_types/test_pprint.py` holds the class to it, so a function a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    PrettyPrinter = PrettyPrinter

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Pprint has no instances — send its functions to the class, "
            "as in Pprint.pprint(data, width=40)"
        )

    @staticmethod
    def pprint(  # noqa: PLR0913 — pprint's own parameters
        object: object,  # noqa: A002 — pprint's name
        stream: object = None,
        indent: object = 1,
        width: object = 80,
        depth: object = None,
        *,
        compact: Flag = False,
        expand: Flag = False,
        sort_dicts: Flag = True,
        underscore_numbers: Flag = False,
    ) -> NoneClass:
        _stream(stream, "pprint")
        printer = _printer(
            pprint.PrettyPrinter,
            "pprint",
            indent,
            width,
            depth,
            compact=compact,
            expand=expand,
            sort_dicts=sort_dicts,
            underscore_numbers=underscore_numbers,
        )
        print(_shown(printer.pformat(_crossed(object))))  # noqa: T201
        return none

    @staticmethod
    def pformat(  # noqa: PLR0913 — pprint's own parameters
        object: object,  # noqa: A002 — pprint's name
        indent: object = 1,
        width: object = 80,
        depth: object = None,
        *,
        compact: Flag = False,
        expand: Flag = False,
        sort_dicts: Flag = True,
        underscore_numbers: Flag = False,
    ) -> Str:
        printer = _printer(
            pprint.PrettyPrinter,
            "pformat",
            indent,
            width,
            depth,
            compact=compact,
            expand=expand,
            sort_dicts=sort_dicts,
            underscore_numbers=underscore_numbers,
        )
        return _shown(printer.pformat(_crossed(object)))

    @staticmethod
    def pp(
        object: object,  # noqa: A002 — pprint's name
        *args: object,
        sort_dicts: Flag = False,
        **kwargs: object,
    ) -> NoneClass:
        # `pprint`'s own keywords, each guarded by `_printer` as it arrives.
        settings = cast("dict[str, Any]", kwargs)
        return Pprint.pprint(object, *args, sort_dicts=sort_dicts, **settings)

    @staticmethod
    def isreadable(object: object) -> Boolean:  # noqa: A002 — pprint's name
        return to_boolean(pprint.isreadable(_crossed(object)))

    @staticmethod
    def isrecursive(object: object) -> Boolean:  # noqa: A002 — pprint's name
        return to_boolean(pprint.isrecursive(_crossed(object)))

    @staticmethod
    def saferepr(object: object) -> Str:  # noqa: A002 — pprint's name
        return _shown(pprint.saferepr(_crossed(object)))
