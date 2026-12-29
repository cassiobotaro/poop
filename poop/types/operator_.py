"""`Operator`, the injected class that mirrors Python's `operator` module.

Built as `Itertools` is
(`doc/adr/0123-operator-is-an-injected-class-mirroring-the-operator-module.md`):
every name in `operator.__all__` is reachable on the class under that name
and with its parameters. `attrgetter`, `itemgetter` and `methodcaller` are
classes in CPython, and are attributes holding POOP classes here; the rest
are messages.

Each function does what its operator does in a POOP program. The binary
operators POOP keeps (ADR 27) run through `operator` itself, so they answer
what `a + b` answers. Where POOP replaced the operator with a message
(`-a` with `a.negated()`, `a[k]` with `a.at(k)`, `b in a` with
`a.includes(b)`), the function sends that message.
"""

import operator
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_block, a_collection, an_int
from poop.types._at import indexing
from poop.types._bridge import to_python
from poop.types._conversion import slot_value
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._unequal import programs_own
from poop.types._unwrap import _is_absent
from poop.types.boolean import Boolean, to_boolean
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.counter import Counter
from poop.types.deque import Deque
from poop.types.int import Int
from poop.types.list import List
from poop.types.mapping_proxy import entries_of
from poop.types.meta import PoopMeta, class_side
from poop.types.none import none
from poop.types.object import Object
from poop.types.slice import Slice
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from poop.types.none import NoneClass


# Gradual on purpose, as `_sorted`'s kwargs are: the operands are whatever the
# program sends, and the answer is whatever their own operator answers.
_op: Any = operator

# What `operator.concat` calls a sequence. CPython asks for `__getitem__`,
# which POOP's collections do not define (`at` replaces it).
_SEQUENCES = (Str, Bytes, ByteArray, List, Tuple)


def _send(receiver: object, selector: str, *args: object) -> Any:  # noqa: ANN401 — the answer is the receiver's
    """`receiver.selector(*args)`, refused as any send is when not understood."""
    return getattr(receiver, selector)(*args)


def _item(receiver: object, key: object) -> Any:  # noqa: ANN401 — the answer is the receiver's
    """`receiver[key]`: `slice` for a slice of a sequence, `at` for the rest.

    A mapping has no `slice`, and takes one as a key, as Python's does.
    """
    if isinstance(key, Slice) and hasattr(receiver, "slice"):
        return _send(receiver, "slice", key)
    return _send(receiver, "at", key)


def _a_sequence(value: object, selector: str) -> object:
    if isinstance(value, _SEQUENCES) or hasattr(value, "at"):
        return value
    raise mirrors.TypeError(
        f"#{selector} expects a sequence, got {article(type(value).__name__)}"
    )


def _a_name(value: object, selector: str) -> str:
    if isinstance(value, Str):
        return value._value
    raise mirrors.TypeError(
        f"#{selector} expects a str, got {article(type(value).__name__)}"
    )


def _one_argument(
    name: str, args: tuple[object, ...], kwargs: dict[str, object]
) -> object:
    # CPython's own sentence for a getter called with the wrong count.
    if kwargs:
        raise mirrors.TypeError(f"{name} takes no keyword arguments")
    if len(args) != 1:
        raise mirrors.TypeError(f"{name} expected 1 argument, got {len(args)}")
    return args[0]


def _dotted(receiver: Any, path: str) -> Object:  # noqa: ANN401 — any value a program holds
    for part in path.split("."):
        receiver = _send(receiver, "get_attr", Str(part))
    return receiver


@final
class Attrgetter(Object, name="attrgetter"):
    """`attrgetter("name")`: a callable that reads the attribute it was built with."""

    __slots__ = ("_paths",)

    def __init__(self, attr: object, /, *attrs: object) -> None:
        self._paths = tuple(_a_name(each, "attrgetter") for each in (attr, *attrs))

    def __call__(self, /, *args: object, **kwargs: object) -> object:
        receiver = _one_argument("attrgetter", args, kwargs)
        found = [_dotted(receiver, path) for path in self._paths]
        return found[0] if len(found) == 1 else Tuple(*found)

    def __str__(self) -> str:
        return repr(operator.attrgetter(*self._paths))


@final
class Itemgetter(Object, name="itemgetter"):
    """`itemgetter(1)`: a callable that sends `at` with the key it was built with."""

    __slots__ = ("_keys",)

    def __init__(self, item: object, /, *items: object) -> None:
        self._keys = (item, *items)

    def __call__(self, /, *args: object, **kwargs: object) -> object:
        receiver = _one_argument("itemgetter", args, kwargs)
        found = [_item(receiver, key) for key in self._keys]
        return found[0] if len(found) == 1 else Tuple(*found)

    def __str__(self) -> str:
        return repr(operator.itemgetter(*self._keys))


@final
class Methodcaller(Object, name="methodcaller"):
    """`methodcaller("replace", "a", "b")`: a callable that sends that message."""

    __slots__ = ("_args", "_kwargs", "_name")

    def __init__(self, name: object, /, *args: object, **kwargs: object) -> None:
        self._name = Str(_a_name(name, "methodcaller"))
        self._args = args
        self._kwargs = kwargs

    def __call__(self, /, *args: object, **kwargs: object) -> object:
        receiver = _one_argument("methodcaller", args, kwargs)
        return _send(receiver, "get_attr", self._name)(*self._args, **self._kwargs)

    def __str__(self) -> str:
        return repr(operator.methodcaller(str(self._name), *self._args, **self._kwargs))


class _OperatorMeta(PoopMeta):
    """`Operator`'s metaclass: `is_none` and `not_` are its functions.

    Every class answers `is_none()` and `not_()` about itself, class-side
    (ADR 37), and a class-side message is found before the class's own
    entry. `operator.is_none(a)` and `operator.not_(a)` take an operand, so
    on `Operator` these two answer about it instead.
    """

    @class_side
    def is_none(cls, a: Object, /) -> Boolean:  # noqa: N805  # ty: ignore[incompatible-attribute-override] — takes the operand, as `operator`'s does
        return _send(a, "is_none")

    @class_side
    def not_(cls, a: Object, /) -> Boolean:  # noqa: N805  # ty: ignore[incompatible-attribute-override] — takes the operand, as `operator`'s does
        return _send(a, "not_")


@final
class Operator(Object, metaclass=_OperatorMeta, name="Operator"):
    """Python's `operator`, as a class: `xs.reduce(0, Operator.add)`.

    Every name in Python 3.15's `operator.__all__`.
    `tests/test_types/test_operator.py` holds the class to it, so a function a
    later Python adds fails the suite instead of going unmirrored. The dunder
    aliases (`operator.__add__`) are left out, as every dunder is (ADR 15).
    """

    __slots__ = ()

    attrgetter = Attrgetter
    itemgetter = Itemgetter
    methodcaller = Methodcaller

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Operator has no instances — send its functions to the class, "
            "as in Operator.add(1, 2)"
        )

    # --- The binary operators POOP keeps, through `operator` itself ---

    @staticmethod
    def add(a: Object, b: Object, /) -> Object:
        return _op.add(a, b)

    @staticmethod
    def sub(a: Object, b: Object, /) -> Object:
        return _op.sub(a, b)

    @staticmethod
    def mul(a: Object, b: Object, /) -> Object:
        return _op.mul(a, b)

    @staticmethod
    def matmul(a: Object, b: Object, /) -> Object:
        return _op.matmul(a, b)

    @staticmethod
    def truediv(a: Object, b: Object, /) -> Object:
        return _op.truediv(a, b)

    @staticmethod
    def floordiv(a: Object, b: Object, /) -> Object:
        return _op.floordiv(a, b)

    @staticmethod
    def mod(a: Object, b: Object, /) -> Object:
        return _op.mod(a, b)

    @staticmethod
    def pow(a: Object, b: Object, /) -> Object:
        return _op.pow(a, b)

    @staticmethod
    def lshift(a: Object, b: Object, /) -> Object:
        return _op.lshift(a, b)

    @staticmethod
    def rshift(a: Object, b: Object, /) -> Object:
        return _op.rshift(a, b)

    @staticmethod
    def and_(a: Object, b: Object, /) -> Object:
        return _op.and_(a, b)

    @staticmethod
    def or_(a: Object, b: Object, /) -> Object:
        return _op.or_(a, b)

    @staticmethod
    def xor(a: Object, b: Object, /) -> Object:
        return _op.xor(a, b)

    @staticmethod
    def lt(a: Object, b: Object, /) -> Object:
        return _op.lt(a, b)

    @staticmethod
    def le(a: Object, b: Object, /) -> Object:
        return _op.le(a, b)

    @staticmethod
    def eq(a: Object, b: Object, /) -> Object:
        return _op.eq(a, b)

    @staticmethod
    def ne(a: Object, b: Object, /) -> Object:
        return _op.ne(a, b)

    @staticmethod
    def ge(a: Object, b: Object, /) -> Object:
        return _op.ge(a, b)

    @staticmethod
    def gt(a: Object, b: Object, /) -> Object:
        return _op.gt(a, b)

    # --- The in-place operators: `a += b` changes a list, rebinds a number ---

    @staticmethod
    def iadd(a: Object, b: Object, /) -> Object:
        return _op.iadd(a, b)

    @staticmethod
    def isub(a: Object, b: Object, /) -> Object:
        return _op.isub(a, b)

    @staticmethod
    def imul(a: Object, b: Object, /) -> Object:
        return _op.imul(a, b)

    @staticmethod
    def imatmul(a: Object, b: Object, /) -> Object:
        return _op.imatmul(a, b)

    @staticmethod
    def itruediv(a: Object, b: Object, /) -> Object:
        return _op.itruediv(a, b)

    @staticmethod
    def ifloordiv(a: Object, b: Object, /) -> Object:
        return _op.ifloordiv(a, b)

    @staticmethod
    def imod(a: Object, b: Object, /) -> Object:
        return _op.imod(a, b)

    @staticmethod
    def ipow(a: Object, b: Object, /) -> Object:
        return _op.ipow(a, b)

    @staticmethod
    def ilshift(a: Object, b: Object, /) -> Object:
        return _op.ilshift(a, b)

    @staticmethod
    def irshift(a: Object, b: Object, /) -> Object:
        return _op.irshift(a, b)

    @staticmethod
    def iand(a: Object, b: Object, /) -> Object:
        return _op.iand(a, b)

    @staticmethod
    def ior(a: Object, b: Object, /) -> Object:
        return _op.ior(a, b)

    @staticmethod
    def ixor(a: Object, b: Object, /) -> Object:
        return _op.ixor(a, b)

    @staticmethod
    def concat(a: Object, b: Object, /) -> Object:
        return _op.add(_a_sequence(a, "concat"), b)

    @staticmethod
    def iconcat(a: Object, b: Object, /) -> Object:
        return _op.iadd(_a_sequence(a, "iconcat"), b)

    # --- The operators POOP replaced with a message send that message ---

    @staticmethod
    def neg(a: Object, /) -> Object:
        return _send(a, "negated")

    @staticmethod
    def pos(a: Object, /) -> Object:
        return _send(a, "positive")

    @staticmethod
    def abs(a: Object, /) -> Object:
        return _send(a, "abs")

    @staticmethod
    def invert(a: Object, /) -> Object:
        return _send(a, "bit_invert")

    @staticmethod
    def inv(a: Object, /) -> Object:
        return _send(a, "bit_invert")

    @staticmethod
    def truth(a: Object, /) -> Boolean:
        return to_boolean(a)

    @staticmethod
    def is_(a: Object, b: Object, /) -> Boolean:
        return _send(a, "is_identical", b)

    @staticmethod
    def is_not(a: Object, b: Object, /) -> Boolean:
        return _send(a, "not_identical", b)

    @staticmethod
    def is_not_none(a: Object, /) -> Boolean:
        return _send(a, "not_none")

    @staticmethod
    def contains(a: Object, b: Object, /) -> Boolean:
        return _send(a, "includes", b)

    @staticmethod
    def getitem(a: Object, b: Object, /) -> object:
        return _item(a, b)

    @staticmethod
    def setitem(a: Object, b: Object, c: Object, /) -> NoneClass:
        _send(a, "at_put", b, c)
        return none

    @staticmethod
    def delitem(a: Object, b: Object, /) -> NoneClass:
        # `del a[b]` is refused with its subscript (`no_subscript`); `pop`
        # removes the same entry, except from a `deque`, whose `pop` takes no
        # index, and from a program's class, which wrote the slot itself.
        if isinstance(a, Deque):
            with indexing(a, a._items, b, "delitem"):
                del a._items[cast("int", b)]
        elif programs_own(type(a), "__delitem__"):
            _op.delitem(cast("Any", a), b)
        elif isinstance(a, Counter) and b not in a:
            pass  # Python's `del counter[key]` lets a missing key be
        elif _is_absent(b) and entries_of(a) is None:
            # `pop` with no index takes the last; an index that is `None` is none.
            an_int(b, "delitem", "b")
        else:
            _send(a, "pop", b)
        return none

    @staticmethod
    def index(a: Object, /) -> Int:
        if isinstance(a, (Int, Boolean)):
            return Int(_op.index(to_python(a)))
        own = slot_value(a, "__index__")
        if own is not MISSING:
            return Int(own)
        raise mirrors.TypeError(
            f"#index expects an int, got {article(type(a).__name__)}"
        )

    @staticmethod
    def countOf(a: Object, b: Object, /) -> Int:
        return Int(
            sum(1 for item in a_collection(a, "countOf") if item is b or item == b)
        )

    @staticmethod
    def indexOf(a: Object, b: Object, /) -> Int:
        for position, item in enumerate(a_collection(a, "indexOf")):
            if item is b or item == b:
                return Int(position)
        raise mirrors.ValueError("indexOf: the value is not in the collection")

    @staticmethod
    def length_hint(obj: Object, default: Int | int = 0, /) -> Int:
        fallback = an_int(default, "length_hint", "default")
        try:
            return Int(_op.length_hint(obj, fallback))
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrored_value_error(exc) from None
        except TypeError as exc:
            # The one `TypeError` CPython lets out of `length_hint` is its
            # refusal of a hint that is not an `int`, which names the slot:
            # `H.__length_hint__() must return an int, not str`. A `TypeError`
            # the hint itself raises answers the default (ADR 281).
            reraise_programs_own(exc)
            got = str(exc).rpartition(", not ")[2]
            raise mirrors.TypeError(
                f"{type(obj).__name__}'s length hint must be an int, got {article(got)}"
            ) from None

    @staticmethod
    def call(obj: Object, /, *args: object, **kwargs: object) -> object:
        return a_block(obj, "call")(*args, **kwargs)
