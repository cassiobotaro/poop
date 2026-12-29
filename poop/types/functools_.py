"""`Functools`, the injected class that mirrors Python's `functools` module.

Built as `Itertools` is
(`doc/adr/0124-functools-is-an-injected-class-mirroring-the-functools-module.md`):
a name of `functools` is reachable on the class under that name and with its
parameters. `partial` is a class in CPython and an attribute holding a POOP
class here; `Placeholder` is an attribute holding its singleton; the rest are
messages.

The decorators are written with `@` or called on a block, as in Python
(ADR 259): `@Functools.cache` over a method binds its receiver, and
`Functools.cache(block)` answers the cached block.
"""

import annotationlib
import functools
from types import FunctionType, MethodType
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._alias import unalias
from poop.types._argument import a_block, a_class, a_collection
from poop.types._live import Crossing, live
from poop.types._message import article, cannot_be_hashed
from poop.types._raised import reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent
from poop.types.block import Block, BoundBlock
from poop.types.boolean import Boolean, to_boolean
from poop.types.dict import Dict
from poop.types.error import Error
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass


def _answer(fn: Callable[..., object], /, *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the block's own answer
    """`fn(*args, **kwargs)`, with an unhashable argument refused in POOP's words."""
    try:
        return fn(*args, **kwargs)
    except TypeError as exc:
        reraise_programs_own(exc)
        worded = cannot_be_hashed(exc)
        if worded is None:
            raise
        raise mirrors.TypeError(worded) from None


@final
class PlaceholderType(Object, name="PlaceholderType"):
    """`Functools.Placeholder`: the hole a `partial` leaves for a later argument."""

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> PlaceholderType:
        return _PLACEHOLDER

    def __str__(self) -> str:
        return "Placeholder"


_PLACEHOLDER: PlaceholderType = object.__new__(PlaceholderType)


def _native_args(args: tuple[object, ...]) -> tuple[object, ...]:
    return tuple(functools.Placeholder if arg is _PLACEHOLDER else arg for arg in args)


def _poop_args(args: tuple[object, ...]) -> Tuple:
    # Every other argument is the POOP value the program handed in.
    return Tuple(
        *(
            _PLACEHOLDER if arg is functools.Placeholder else cast("Object", arg)
            for arg in args
        )
    )


# A partial's keywords hold the program's own values.
_AS_IT_IS = Crossing(lambda value: value, lambda value: value)


@final
class Partial(Object, name="partial"):
    """`partial(block, 1)`: `block` with its first arguments already given.

    `func`, `args` and `keywords` are attributes, as in Python.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(self, func: object, /, *args: object, **keywords: object) -> None:
        block = a_block(func, "partial")
        if any(value is _PLACEHOLDER for value in keywords.values()):
            raise mirrors.TypeError(
                "Placeholder cannot be passed as a keyword argument"
            )
        # A partial of a partial is one over the innermost block, as Python's is.
        target = block._native if isinstance(block, Partial) else block
        try:
            self._native = functools.partial(target, *_native_args(args), **keywords)
        except TypeError as exc:
            # `trailing Placeholders are not allowed` names nothing POOP forbids.
            reraise_programs_own(exc)
            raise mirrors.TypeError(str(exc)) from None

    def __call__(self, /, *args: object, **kwargs: object) -> object:
        try:
            return self._native(*args, **kwargs)
        except TypeError as exc:
            reraise_programs_own(exc)
            if "missing positional arguments" not in str(exc):
                raise
            raise mirrors.TypeError(
                "partial expects an argument for every Placeholder"
            ) from None

    def __get__(self, obj: object, owner: object = None) -> object:
        # A method where it is a class attribute, as Python's is since 3.14:
        # the receiver goes after the arguments it holds.
        return self if obj is None else BoundBlock(MethodType(self, obj))

    @property
    def func(self) -> object:
        return self._native.func

    @property
    def args(self) -> Tuple:
        return _poop_args(self._native.args)

    @property
    def keywords(self) -> Dict:
        return live(self._native.keywords, _AS_IT_IS)

    def __str__(self) -> str:
        return repr(self._native)


@final
class KeyWrapper(Object, name="KeyWrapper"):
    """What the key `cmp_to_key` answers makes of an element.

    Orders by the comparison block: two wrappers compare as the block's answer
    for their elements compares with 0, as Python's do.
    """

    __slots__ = ("_cmp", "_obj")

    def __init__(self, cmp: Callable[..., object], obj: object) -> None:
        self._cmp = cmp
        self._obj = obj

    @property
    def obj(self) -> object:
        return self._obj

    def _compared(self, other: object) -> Any:  # noqa: ANN401 — the block's answer
        if not isinstance(other, KeyWrapper):
            raise mirrors.TypeError(
                f"KeyWrapper compares with a KeyWrapper, got {article(type(other).__name__)}"
            )
        answer = self._cmp(self._obj, other._obj)
        if not isinstance(answer, Int):
            raise mirrors.TypeError(
                "#cmp_to_key's block must answer an int, "
                f"got {article(type(answer).__name__)}"
            )
        return answer._value

    def __lt__(self, other: object) -> Boolean:
        return to_boolean(self._compared(other) < 0)

    def __le__(self, other: object) -> Boolean:
        return to_boolean(self._compared(other) <= 0)

    def __gt__(self, other: object) -> Boolean:
        return to_boolean(self._compared(other) > 0)

    def __ge__(self, other: object) -> Boolean:
        return to_boolean(self._compared(other) >= 0)

    def __eq__(self, other: object) -> Boolean:
        return to_boolean(self._compared(other) == 0)

    # Unhashable, as Python's is.
    __hash__ = None

    def __str__(self) -> str:
        return "<KeyWrapper>"


@final
class CacheInfo(Object, name="CacheInfo"):
    """What `cache_info` answers: `hits`, `misses`, `maxsize`, `currsize`."""

    __slots__ = ("_info",)

    def __init__(self, info: functools._CacheInfo) -> None:
        self._info = info

    @property
    def hits(self) -> Int:
        return Int(self._info.hits)

    @property
    def misses(self) -> Int:
        return Int(self._info.misses)

    @property
    def maxsize(self) -> Int | NoneClass:
        return none if self._info.maxsize is None else Int(self._info.maxsize)

    @property
    def currsize(self) -> Int:
        return Int(self._info.currsize)

    def __str__(self) -> str:
        maxsize = "None" if self._info.maxsize is None else self._info.maxsize
        return (
            f"CacheInfo(hits={self._info.hits}, misses={self._info.misses}, "
            f"maxsize={maxsize}, currsize={self._info.currsize})"
        )


@final
class LruCacheWrapper(Object, name="lru_cache_wrapper"):
    """A block whose answers are kept, as `cache` and `lru_cache` answer.

    CPython names its class `_lru_cache_wrapper`; POOP drops the underscore,
    because no class a program can hold answers a private name (ADR 15).
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(self, /, *_args: object, **_kwargs: object) -> None:
        raise mirrors.TypeError(
            "lru_cache_wrapper has no constructor — Functools.lru_cache answers one"
        )

    @classmethod
    def _of(
        cls, block: Callable[..., object], maxsize: int | None, *, typed: bool
    ) -> LruCacheWrapper:
        made = object.__new__(cls)
        made._native = functools.lru_cache(maxsize=maxsize, typed=typed)(block)
        return made

    def __call__(self, /, *args: object, **kwargs: object) -> object:
        return _answer(self._native, *args, **kwargs)

    def __get__(self, obj: object, owner: object = None) -> object:
        # A method in a class body, as Python's binds its receiver.
        return self if obj is None else BoundBlock(MethodType(self, obj))

    def cache_info(self) -> CacheInfo:
        return CacheInfo(self._native.cache_info())

    def cache_clear(self) -> NoneClass:
        self._native.cache_clear()
        return none

    def cache_parameters(self) -> Dict:
        answer = Dict()
        parameters = self._native.cache_parameters()
        maxsize = parameters["maxsize"]
        answer._data[Str("maxsize")] = none if maxsize is None else Int(maxsize)
        answer._data[Str("typed")] = to_boolean(parameters["typed"])
        return answer

    def __str__(self) -> str:
        return "<lru_cache_wrapper>"


def _a_maxsize(value: object) -> int | None:
    if _is_absent(value):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, Int):
        return max(value._value, 0)
    raise mirrors.TypeError(
        "#lru_cache's maxsize must be an int, none or a block, "
        f"got {article(type(value).__name__)}"
    )


def _registered_class(cls: FunctionType) -> type:
    """The class `register` files an implementation handed in place of a class under.

    `@f.register` with no argument hands the implementation over in place of
    a class, and Python reads the class off the first annotated parameter, as
    `register(func)` does (`doc/adr/0293-register-reads-the-class-off-an-annotation.md`).
    """
    hints = annotationlib.get_annotations(cls, format=annotationlib.Format.FORWARDREF)
    annotated = [value for name, value in hints.items() if name != "return"]
    if not annotated:
        raise mirrors.TypeError(
            "#register expects a class, or a method whose first parameter is "
            f"annotated with one, as in def show_int(self, x: int) — {cls.__name__} "
            "has no annotation"
        )
    first = annotated[0]
    if not isinstance(first, type):
        raise mirrors.TypeError(
            "#register expects a class, or a method whose first parameter is "
            f"annotated with one — {cls.__name__}'s annotation is not one class"
        )
    return first


@final
class SingleDispatch(Object, name="singledispatch"):
    """A block that runs the implementation registered for its first argument's class.

    `register(cls, block)` adds one, `dispatch(cls)` answers the one a class
    gets, and `registry` is the mapping of every registration, as in Python.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(self, /, *_args: object, **_kwargs: object) -> None:
        raise mirrors.TypeError(
            "singledispatch has no constructor — Functools.singledispatch answers one"
        )

    @classmethod
    def _of(cls, block: Callable[..., object]) -> SingleDispatch:
        made = object.__new__(cls)
        made._native = functools.singledispatch(block)
        return made

    def __call__(self, /, *args: object, **kwargs: object) -> object:
        if not args:
            raise mirrors.TypeError(
                "singledispatch dispatches on its first argument, got none"
            )
        if isinstance(args[0], Error):
            return self._native.dispatch(args[0].kind())(*args, **kwargs)
        return self._native(*args, **kwargs)

    def __get__(self, obj: object, owner: object = None) -> object:
        # A method in a class body dispatches on its receiver, as Python's
        # does; `singledispatchmethod` dispatches on the argument after it.
        return self if obj is None else BoundBlock(MethodType(self, obj))

    def register(self, cls: object, func: object = MISSING) -> object:
        if func is MISSING and isinstance(cls, FunctionType):
            return self.register(_registered_class(cls), cls)
        klass = a_class(unalias(cls), "register")
        if not isinstance(klass, type):
            raise mirrors.TypeError(
                f"#register expects a class, got {article(type(cls).__name__)}"
            )
        if func is MISSING:
            return Block(lambda block: self.register(klass, block))
        block = a_block(func, "register")
        self._native.register(klass, block)
        return block

    def dispatch(self, cls: object) -> object:
        klass = a_class(unalias(cls), "dispatch")
        if not isinstance(klass, type):
            raise mirrors.TypeError(
                f"#dispatch expects a class, got {article(type(cls).__name__)}"
            )
        return self._native.dispatch(klass)

    @property
    def registry(self) -> Dict:
        answer = Dict()
        for klass, impl in self._native.registry.items():
            # `object` is the fallback's key; POOP's root class stands for it.
            answer._data[cast("Object", Object if klass is object else klass)] = impl
        return answer

    def __str__(self) -> str:
        return "<singledispatch>"


def _a_method(value: object, selector: str) -> Any:  # noqa: ANN401 — a block, or what a class body wraps one in
    if isinstance(value, (classmethod, staticmethod)):
        return value
    return a_block(value, selector)


@final
class _Dispatching(Block[..., object], name="block"):
    """A `singledispatchmethod` read off an object or its class.

    It registers too, as Python's does: `obj.message.register(str, block)`.
    """

    __slots__ = ("_method",)

    def __init__(
        self, method: SingleDispatchMethod, send: Callable[..., object]
    ) -> None:
        super().__init__(send)
        self._method = method

    def register(self, cls: object, method: object = MISSING) -> object:
        return self._method.register(cls, method)


@final
class SingleDispatchMethod(Object, name="singledispatchmethod"):
    """A message that runs the implementation registered for the class of its
    first argument after the receiver, as Python's `singledispatchmethod`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(self, func: object) -> None:
        self._native = functools.singledispatchmethod(
            _a_method(func, "singledispatchmethod")
        )

    def register(self, cls: object, method: object = MISSING) -> object:
        if method is MISSING and isinstance(
            cls, (FunctionType, classmethod, staticmethod)
        ):
            written = cls if isinstance(cls, FunctionType) else cls.__func__
            return self.register(_registered_class(cast("FunctionType", written)), cls)
        klass = a_class(unalias(cls), "register")
        if not isinstance(klass, type):
            raise mirrors.TypeError(
                f"#register expects a class, got {article(type(cls).__name__)}"
            )
        if method is MISSING:
            return Block(lambda block: self.register(klass, block))
        written = _a_method(method, "register")
        self._native.register(klass, written)
        return written

    def __get__(self, obj: object, owner: object = None) -> object:
        kind = cast("type | None", owner)
        bound = self._native.__get__(obj, kind)

        def send(*args: object, **kwargs: object) -> object:
            if args and isinstance(args[0], Error):
                chosen = self._native.dispatcher.dispatch(args[0].kind())
                return cast("Any", chosen).__get__(obj, kind)(*args, **kwargs)
            return bound(*args, **kwargs)

        return _Dispatching(self, send)

    def __str__(self) -> str:
        return "<singledispatchmethod>"


def _names(value: object, message: str) -> tuple[str, ...]:
    return tuple(str(name) for name in a_collection(value, message))


def _booleaned(compare: Callable[[object, object], object]) -> Callable[..., object]:
    """`compare`, one of the comparisons `total_ordering` writes, answering a
    `bool` as a POOP `Boolean`."""

    @functools.wraps(compare)
    def answer(self: object, other: object) -> object:
        result = compare(self, other)
        return result if result is NotImplemented else to_boolean(bool(result))

    return answer


_ORDER = ("__lt__", "__le__", "__gt__", "__ge__")


@final
class Functools(Object, name="Functools"):
    """Python's `functools`, as a class: `Functools.reduce(Operator.add, xs)`.

    Every name of Python 3.15's `functools`, and each decorator is used as
    Python's is, with `@` (ADR 259).
    `tests/test_types/test_functools.py` holds the class to that list.
    """

    __slots__ = ()

    partial = Partial
    Placeholder = _PLACEHOLDER
    # Python's own: each is a descriptor a class body holds, and answers what
    # its method answers.
    cached_property = functools.cached_property
    partialmethod = functools.partialmethod
    singledispatchmethod = SingleDispatchMethod
    WRAPPER_ASSIGNMENTS = Tuple(*(Str(name) for name in functools.WRAPPER_ASSIGNMENTS))
    WRAPPER_UPDATES = Tuple(*(Str(name) for name in functools.WRAPPER_UPDATES))

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Functools has no instances — send its functions to the class, "
            "as in Functools.reduce(lambda a, b: a + b, [1, 2, 3])"
        )

    @staticmethod
    def reduce(
        function: object, iterable: object, /, initial: object = MISSING
    ) -> object:
        block = a_block(function, "reduce", param="a, b")
        items = iter(a_collection(iterable, "reduce"))
        if initial is MISSING:
            try:
                initial = next(items)
            except StopIteration:
                raise mirrors.TypeError(
                    "#reduce of an empty collection needs an initial value"
                ) from None
        return functools.reduce(block, items, initial)

    @staticmethod
    def cmp_to_key(mycmp: object) -> Block[[object], KeyWrapper]:
        block = a_block(mycmp, "cmp_to_key", param="a, b")
        return Block(lambda obj: KeyWrapper(block, obj))

    @staticmethod
    def cache(user_function: object, /) -> LruCacheWrapper:
        return LruCacheWrapper._of(a_block(user_function, "cache"), None, typed=False)

    @staticmethod
    def lru_cache(maxsize: object = 128, typed: object = False) -> object:
        flag = bool(typed)
        if callable(maxsize) and not isinstance(maxsize, type):
            # `lru_cache(block)`, as Python takes `lru_cache(user_function)`.
            return LruCacheWrapper._of(maxsize, 128, typed=flag)
        size = _a_maxsize(maxsize)
        return Block(
            lambda user_function: LruCacheWrapper._of(
                a_block(user_function, "lru_cache"), size, typed=flag
            )
        )

    @staticmethod
    def singledispatch(func: object) -> SingleDispatch:
        return SingleDispatch._of(a_block(func, "singledispatch"))

    @staticmethod
    def total_ordering(klass_: object) -> object:
        klass = a_class(klass_, "total_ordering")
        if not isinstance(klass, type):
            raise mirrors.TypeError(
                f"#total_ordering expects a class, got {article(type(klass_).__name__)}"
            )
        before = {name: klass.__dict__.get(name) for name in _ORDER}
        try:
            functools.total_ordering(klass)
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrors.ValueError(
                "#total_ordering needs the class to define one ordering "
                "comparison: <, <=, > or >="
            ) from None
        for name in _ORDER:
            written = klass.__dict__.get(name)
            if written is not before[name]:
                setattr(
                    klass,
                    name,
                    _booleaned(cast("Callable[[object, object], object]", written)),
                )
        return klass

    @staticmethod
    def update_wrapper(
        wrapper: object,
        wrapped: object,
        assigned: object = MISSING,
        updated: object = MISSING,
    ) -> object:
        block = a_block(wrapper, "update_wrapper")
        names = (
            functools.WRAPPER_ASSIGNMENTS
            if assigned is MISSING
            else _names(assigned, "update_wrapper")
        )
        dicts = (
            functools.WRAPPER_UPDATES
            if updated is MISSING
            else _names(updated, "update_wrapper")
        )
        # A lambda reaches here as a block, whose own slots hold no names:
        # the function inside it is what takes the wrapped one's.
        target = block._fn if isinstance(block, Block) else block
        inner = wrapped._fn if isinstance(wrapped, Block) else wrapped
        functools.update_wrapper(
            target, cast("Callable[..., object]", inner), names, dicts
        )
        return block

    @staticmethod
    def wraps(
        wrapped: object, assigned: object = MISSING, updated: object = MISSING
    ) -> Block[[object], object]:
        return Block(
            lambda wrapper: Functools.update_wrapper(
                wrapper, wrapped, assigned, updated
            )
        )
