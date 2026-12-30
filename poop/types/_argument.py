"""Argument refusals worded as POOP, for the arguments many messages share.

The wrappers word the failures they *raise*. The ones CPython raises on their
behalf, about an argument it was handed, name the banned builtin as a call
(`isinstance() arg 2 must be a type`), or subscripting and a dunder in one
breath (`slice indices must be integers or None or have an __index__ method`).
They fall into a handful of families shared by many receivers, which is why the
wording lives here rather than being written out once per receiver; the
mechanical sweep in `tests/test_no_python_wording.py` is what finds them.
"""

import decimal
import fractions
import operator
from collections.abc import Callable, Iterable, Mapping, Sequence, Sized
from typing import TYPE_CHECKING, Literal, SupportsIndex, cast, overload

from poop.types import mirrors
from poop.types._message import article
from poop.types._raw import BUFFERS, Buffer, _faithful
from poop.types._sentinel import MISSING

# circular: _alias -> object -> _argument
lazy from poop.types._alias import unalias

# circular: _bridge, _mapping and mapping_proxy all import _argument
lazy from poop.types._bridge import to_python
lazy from poop.types._lookup import Lookup, is_lookup
lazy from poop.types._mapping import _MappingMixin

# circular: _unwrap -> boolean -> _argument
lazy from poop.types._unwrap import _is_absent, _searched
lazy from poop.types.boolean import Boolean
lazy from poop.types.list import List
lazy from poop.types.mapping_proxy import MappingProxy

# circular: string imports _argument
lazy from poop.types.string import Str
lazy from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from poop.types.none import NoneClass
    from poop.types.object import Object


# The optional `key` of `sorted` / `sort` / `min` / `max`: a block over the
# element, or absent either way a POOP program can leave it out. `a_key` is
# what narrows one to the block.
type Key[T] = Callable[[T], object] | NoneClass | None


def no_arguments(
    cls: type, args: tuple[object, ...], kwargs: dict[str, object]
) -> None:
    """Refuse a constructor call that passed anything, in CPython's words.

    For the singletons, whose `__new__` answers the one instance and so takes
    `*args` only to word the refusal: left to CPython, an extra argument named
    `__new__` or `__init__`, where `type(None)(1)` says `NoneType takes no
    arguments`.
    """
    if args or kwargs:
        raise mirrors.TypeError(f"{cls.__name__}() takes no arguments")


def a_class(value: object, selector: str) -> type | tuple[type, ...]:
    """`value` when it can stand for a class, else POOP's refusal.

    `no_isinstance` bans `isinstance(x, T)` and names `x.is_instance(T)`, and
    left to CPython the substitute's own failure would say `isinstance() arg 2
    must be a type, a tuple of types, or a union` — the builtin it replaces,
    spelt as the call it replaces. `issubclass` says the same about itself.
    """
    if isinstance(value, (type, tuple)):
        return value
    raise mirrors.TypeError(
        f"#{selector} expects a class, got {article(type(value).__name__)}"
    )


# The classes that Python builds on another and a mirror does not, under the
# one they count as: a jar of cookies is a `dict` that holds none of a `Dict`.
_KIN: dict[type, tuple[type, ...]] = {}


def counted_as(kind: type, *classes: type) -> None:
    """Have `is_instance` and `is_subclass` find `classes` under `kind`."""
    _KIN[kind] = (*_KIN.get(kind, ()), *classes)


def with_kin(kind: type | tuple[type, ...]) -> tuple[type, ...]:
    """`kind`, or each of them, and what counts as one."""
    kinds = kind if isinstance(kind, tuple) else (kind,)
    return tuple(each for one in kinds for each in (one, *_KIN.get(one, ())))


def fits(
    kinds: object, selector: str, asked: Callable[[type | tuple[type, ...]], bool]
) -> bool:
    """Whether `asked` holds for a class, or for any class of a tuple.

    `isinstance` and `issubclass` take a tuple, of tuples too, and stop at the
    first class that answers yes. `unalias` because a bare `int` resolves to
    the alias that makes a *call* mean conversion, and an `Int` is not an
    instance of it.
    """
    if isinstance(kinds, Tuple):
        return any(fits(kind, selector, asked) for kind in kinds._items)
    return asked(with_kin(a_class(unalias(kinds), selector)))


def a_bound(value: object, selector: str, role: str) -> int | None:
    """The raw `start`/`end` behind `value`, or POOP's refusal.

    The `start` / `end` of `find`, `index`, `count`, `startswith` and their
    `r`-prefixed twins are positions, and a wrong one left to CPython's
    sequence machinery would answer `slice indices must be integers or None or have an
    __index__ method` names subscripting (which `no_subscript` bans) and a
    dunder (which `no_dunder_attribute` bans) in a single sentence, about a
    `slice` the program never wrote. `_resolve_py_slice` guards the real
    `slice` message for the same reason; this is the same guard for the
    messages that carry bounds without one.

    Unwraps as well as guards, so a call site spells one helper rather than
    `_unwrap(start, None)` beside a guard. An optional `an_int`: absent is
    `None`.
    """
    return an_int(value, selector, role, None)


@overload
def text_like(
    value: object, selector: str, expected: str
) -> str | bytes | bytearray: ...
@overload
def text_like[T](
    value: object, selector: str, expected: str, kinds: tuple[type[T], ...]
) -> T: ...
def text_like[T](
    value: object,
    selector: str,
    expected: str,
    kinds: tuple[type[T], ...] | None = None,
) -> T | str | bytes | bytearray:
    """The raw value behind a text argument, or POOP's refusal.

    CPython answers `center() argument 2 must be a byte string of length 1,
    not int` and `replace() argument 1 must be str, not int` — the message
    spelt as a call, every time. `a_needle` makes the same move for the block
    case; this covers the rest of the family.

    `kinds` narrows what counts as text for the caller that needs it: an
    encoding name and a byte order are `str` and nothing else, so accepting
    `b"utf-8"` here would only move their refusal one line down, into the
    branch that reports a *value* — the split `byte_order` below exists to
    keep straight.
    """
    raw = _faithful(value)
    # Two spellings of the default, as ty refuses one on a generic tuple: the
    # overload without `kinds` answers the three text kinds, and this is them.
    if isinstance(raw, kinds if kinds is not None else (str, bytes, bytearray)):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects {expected}, got {article(type(value).__name__)}"
    )


@overload
def a_needle(receiver: object, sub: object, selector: str, expected: str) -> str: ...
@overload
def a_needle[T](
    receiver: object,
    sub: object,
    selector: str,
    expected: str,
    kinds: tuple[type[T], ...],
) -> T | int: ...
def a_needle[T](
    receiver: object,
    sub: object,
    selector: str,
    expected: str,
    kinds: tuple[type[T], ...] | None = None,
) -> T | str | int:
    """The substring or subsequence a search looks for, or POOP's refusal.

    `find` / `rfind` / `index` / `rindex` / `count` keep their *text* meaning on
    `Str`, `Bytes` and `ByteArray`, where `_IterableMixin`'s twins take a block
    — so a reader arriving from `[1, 2].find(block)` writes a block here.
    CPython answers `find() argument 1 must be str, not block` — the method
    as a call, in a sentence that never says which message was sent.

    The block refusal names the class the message was sent to, read from
    `receiver` rather than parsed out of `expected`, the phrase describing the
    *argument*: from there `b"abc".count(block)` would blame "an int" — the
    last thing the argument may be, not the receiver.

    The byte receivers accept an integer as well as a subsequence, which is
    CPython's rule (`b"ab".count(97)` is 1), so `expected` carries what this
    receiver takes.
    """
    # Two spellings of the default, as in `text_like`: the overload without
    # `kinds` answers `str`, and this is the tuple it stands for.
    wanted = kinds if kinds is not None else (str,)
    if not isinstance(sub, Str) and callable(sub):
        text = str in wanted
        sought = "substring" if text else "subsequence"
        wanted = "the text to look for" if text else "what to look for"
        raise mirrors.TypeError(
            f"{type(receiver).__name__}'s #{selector} searches for a {sought} — "
            f"it takes {wanted}, not a block"
        )
    raw = _faithful(sub)
    # `kinds` is the receiver's, not a fixed set: `b"ab".count("x")` must be
    # refused here rather than pass the guard and reach CPython, and the byte
    # receivers additionally take an integer (`b"ab".count(97)` is 1), which is
    # what `__index__` admits.
    if isinstance(raw, wanted):
        return raw
    if bytes in wanted and isinstance(raw, SupportsIndex):
        return operator.index(raw)
    raise mirrors.TypeError(
        f"#{selector} expects {expected}, got {article(type(sub).__name__)}"
    )


def a_fill[T: Sized](
    value: object, selector: str, expected: str, kinds: tuple[type[T], ...]
) -> T | None:
    """The optional fill of `center` / `ljust` / `rjust`, or POOP's refusal.

    `None` when the fill is absent. CPython words a wrong fill three ways, none
    of them POOP's: `The fill character must be a unicode character, not int`,
    `The fill character must be exactly one character long`, and on the byte
    twins `center(): argument 2 must be a byte string of length 1, not a bytes
    object of length 2` — the message spelt as a call.
    """
    if _is_absent(value):
        return None
    raw = text_like(value, selector, expected, kinds)
    if len(raw) != 1:
        raise mirrors.TypeError(
            f"#{selector} expects {expected}, "
            f"got {article(type(value).__name__)} of length {len(raw)}"
        )
    return raw


@overload
def bytes_like(value: object, selector: str) -> Buffer: ...
@overload
def bytes_like(
    value: object, selector: str, *, optional: Literal[True]
) -> Buffer | None: ...
def bytes_like(
    value: object, selector: str, *, optional: bool = False
) -> Buffer | None:
    """The raw bytes behind an argument, or POOP's refusal.

    The byte twins of everything `text_like` guards on `Str`. CPython answers
    `a bytes-like object is required, not 'str'` on both byte wrappers — a
    sentence with no receiver, no message and no substitute, and one the
    wording sweep cannot see: it carries no call, no dunder and no operator.
    """
    # `optional` for the strip family, whose argument is genuinely absent by
    # default — CPython's own `strip arg must be None or str` names that case.
    if optional and _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, BUFFERS):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects bytes, got {article(type(value).__name__)}"
    )


@overload
def a_block[F: Callable[..., object]](
    value: F | MISSING,
    selector: str,
    role: str = "a block",
    param: str = "item",
    spelt: str | None = None,
) -> F: ...
@overload
def a_block(
    value: object,
    selector: str,
    role: str = "a block",
    param: str = "item",
    spelt: str | None = None,
) -> Callable[..., object]: ...
def a_block(
    value: object,
    selector: str,
    role: str = "a block",
    param: str = "item",
    spelt: str | None = None,
) -> Callable[..., object]:
    """`value`, or a refusal naming the message and the argument it wanted.

    Answers the block as the caller typed it — a `Callable[[], T]` comes back
    as one — so a message's answer keeps the block's own type through the
    guard; anything else comes back as the bare callable it was found to be.

    `_require_block`'s call-site twin for the messages that take a block. Its
    docstring makes the argument: "resolve what you need before running
    anything, so the failure lands where the mistake was written rather than
    after a deferred block has had side effects." `Try` and `With` apply it,
    and so does the collection protocol, where blocks are what POOP replaced
    every control structure *with*.

    Left to the deferred call, a non-block would go wrong three ways: most
    messages would leak `'int' object is not callable` — true of every POOP
    object, and silent about what was expected; `map`, `filter` and
    `filter_false` would **accept it in silence**, because they answer a view
    and call nothing until it is walked; and the `if_*` family would report or
    not depending on the *receiver's value*, `True.if_true(5)` refusing while
    `True.if_false(5)` says nothing. A program could ship a mistake that only
    reports on the branch it does not usually take.
    """
    if callable(value):
        return value
    # `lambda: …` for a zero-argument block, not `lambda : …` — the branch
    # family and the `if_none` pair take no parameter at all. `spelt` is the
    # whole argument list for a message taking two blocks, so the hint shows
    # both.
    if spelt is None:
        spelt = f"lambda {param}: …" if param else "lambda: …"
    # `nothing` for an argument that was never passed. Without it, a missing
    # block would fall through to CPython's call machinery, which builds its
    # sentence from the *function's* qualname — and the mixins are cloaked as
    # `object`, since no single builtin name is true for every wrapper that
    # inherits them. So `[1, 2].map()` would blame `object.map()`: a name a
    # program can write, for a class that does not answer `#map`, checkable in
    # one line and the opposite of what the refusal just said.
    got = "nothing" if value is MISSING else article(type(value).__name__)
    raise mirrors.TypeError(
        f"#{selector} expects {role}, got {got} — write .{selector}({spelt})"
    )


def a_text(value: object, selector: str, role: str, default: str) -> str:
    """The raw `str` behind an optional text keyword, or POOP's refusal.

    `print`'s `end` and `sep` go to `builtins.print`. Through `_unwrap`, which
    passes anything through, a wrong one would answer CPython's `end must be
    None or a string, not int` — no receiver, no message, from the most-sent
    message in the language. Worded as `an_int` words its roles.
    """
    if _is_absent(value):
        return default
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str, got {article(type(value).__name__)}"
    )


def a_boolean(value: object, selector: str) -> Boolean:
    """`value` as the `Boolean` a boolean-algebra message takes, or a refusal.

    `xor` and `eqv` are the two Smalltalk messages on `Boolean` that take a
    value rather than a block, so no block guard covers them: unguarded,
    `False.xor(5)` would answer `5` — an int from a boolean message — and
    `True.eqv("abc")` would answer `abc`. Folding through truthiness is the
    alternative, and would accept silently what `and_`/`or_` refuse.
    """
    if isinstance(value, Boolean):
        return value
    raise mirrors.TypeError(
        f"#{selector} expects a bool, got {article(type(value).__name__)}"
    )


def a_key(value: object, selector: str) -> Callable[..., object]:
    """The optional `key` of `sorted` / `sort` / `min` / `max`, or a refusal.

    Absent by default, unlike every other block slot, so it cannot go through
    `a_block` — and unguarded it would answer CPython's `'int' object is not
    callable` from inside the sort rather than at the call the reader wrote.

    Absence is the caller's to handle and is already handled there: `_minmax`
    and `_sorted` both omit the kwarg entirely rather than pass `key=None`,
    which matches no `min`/`max`/`sorted` overload. So this only ever sees a key
    the program actually wrote.
    """
    if callable(value):
        return value
    raise mirrors.TypeError(
        f"#{selector}'s key must be a block, got {article(type(value).__name__)} — "
        f"write .{selector}(key=lambda item: …)"
    )


def byte_order(value: object, selector: str) -> Literal["big", "little"]:
    """`"big"` / `"little"`, or POOP's refusal.

    Handed to CPython, the argument of `to_bytes` and `from_bytes` would
    answer `to_bytes() argument 'byteorder' must be str, not int` — the
    message spelt as a call. The two valid spellings are named here rather
    than left to the conversion, so a typo (`"Big"`) is refused by the message
    that takes it.
    """
    if _is_absent(value):
        return "big"
    # Two failures, two classes, as CPython has them: a non-string is a
    # TypeError about the argument's kind, a misspelt one a ValueError about
    # its value. Only the sentences change.
    raw = text_like(value, selector, "a str", (str,))
    if raw == "big" or raw == "little":  # noqa: PLR1714 — two literals, so ty narrows the answer to them
        return raw
    raise mirrors.ValueError(f"byte order must be 'big' or 'little', got {raw!r}")


def max_split(value: object, selector: str) -> int:
    """The raw `maxsplit` of `split` / `rsplit`, or POOP's refusal.

    CPython answers `'str' object cannot be interpreted as an integer` — no
    message, no argument, and "interpreted as" naming a conversion the program
    never asked for. `a_bound` already words the same mistake for positions;
    an absent one is CPython's `-1`, every split there is.
    """
    return an_int(value, selector, "maxsplit", -1)


def a_buffer_to_fill(value: object, selector: str) -> Buffer:
    """The memory behind an argument a message writes to, or POOP's refusal."""
    buffer = bytes_like(value, selector)
    if memoryview(buffer).readonly:
        raise mirrors.TypeError(
            f"#{selector} writes to a bytearray or to a memoryview of one, "
            f"got {article(type(value).__name__)}"
        )
    return buffer


@overload
def an_int(value: object, selector: str, role: str) -> int: ...
@overload
def an_int[D](value: object, selector: str, role: str, default: D) -> int | D: ...
def an_int[D](
    value: object, selector: str, role: str, default: D | MISSING = MISSING
) -> int | D:
    """The raw integer behind `value`, or POOP's refusal.

    `a_bound` for the integers that are not positions: a width, a length, a
    digit count, an index, a byte. CPython answers `'str' object cannot be
    interpreted as an integer` for all of them — the sentence `max_split`
    replaces, and one the wording sweep cannot see, since it carries no call,
    no dunder and no operator.

    `default` is what an absent argument stands for. Without one the argument
    is mandatory, and `none` is refused like any other non-integer.

    Answers through `operator.index`, the Pythonic spelling of "anything with
    an `__index__`": the same objects pass, and the answer is an `int` rather
    than whatever carried the slot.
    """
    if default is not MISSING and _is_absent(value):
        return default
    raw = _faithful(value)
    if isinstance(raw, SupportsIndex):
        return operator.index(raw)
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be an int, got {article(type(value).__name__)}"
    )


@overload
def a_number(value: object, selector: str, *, real: Literal[True]) -> int | float: ...
@overload
def a_number(
    value: object, selector: str, *, real: Literal[False]
) -> int | float | complex: ...
def a_number(value: object, selector: str, *, real: bool) -> int | float | complex:
    """The native number behind `value`, or POOP's refusal.

    For `float.from_number` and `complex.from_number`, Python 3.14's "convert
    a number, and only a number" constructors. CPython refuses the rest with
    `must be real number, not str` — a sentence with no call, dunder or
    operator in it, which is the shape the wording sweep's patterns cannot see,
    so the guard is here rather than a reworded catch.

    `real` is which rung the receiver is: a `float` takes an int, a bool or a
    float; a `complex` takes those and a complex. A `Boolean` folds to its
    integer, as `_searched` already does for it — it is the one wrapper with
    no payload of its own.
    """
    raw = _searched(value)
    if isinstance(raw, int | float) or (not real and isinstance(raw, complex)):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects a {'real ' if real else ''}number, "
        f"got {article(type(value).__name__)}"
    )


def a_real_or_exact(
    value: object, selector: str, *, real: bool = True
) -> int | float | complex | decimal.Decimal | fractions.Fraction:
    """`a_number`'s native, or the `decimal.Decimal` or `fractions.Fraction`
    behind a POOP `Decimal` or `Fraction`.

    `math` and `statistics` take any number with a `__float__`, and the
    functions that keep the kind (`statistics.mean`, `math.prod`, `math.floor`)
    answer a `Decimal` or a `Fraction` for one, as Python's do
    (`doc/adr/0247-math-and-statistics-take-decimals-and-fractions.md`).
    """
    raw = getattr(value, "_value", None)
    if isinstance(raw, decimal.Decimal | fractions.Fraction) and not isinstance(
        value, bool
    ):
        return raw
    return a_number(value, selector, real=real)


def a_real_among_floats(
    value: object, selector: str
) -> int | float | fractions.Fraction:
    """`a_number`'s native, or a `Fraction`'s: what a `float` can be added to.

    `random` and `NormalDist` work in floats, which a `Fraction` joins. A
    `Decimal` refuses to, so Python refuses one there, and so does POOP.
    """
    raw = getattr(value, "_value", None)
    if isinstance(raw, fractions.Fraction):
        return raw
    return a_number(value, selector, real=True)


def a_mapping(value: object, selector: str) -> dict[object, object]:
    """The raw `dict` behind a POOP mapping, or POOP's refusal.

    The one-argument `maketrans` reads every pair of the mapping it takes, and
    CPython refuses anything else as `if you give only one argument to
    maketrans it must be a dict`, the message spelt as a call. A mapping read
    one key at a time is a `Lookup` (`_lookup.py`).

    Answers the crossing as well as the guard: a `Dict` holds `Int` keys, and
    `Int(97) != 97` by the numeric tower's own rule, so CPython would look every
    ordinal up and miss. Each key and value crosses through `to_python`, as
    `_bridge.py` does for a whole `Dict`.
    """
    mapping = value._dict if isinstance(value, MappingProxy) else value
    if isinstance(mapping, _MappingMixin):
        return {to_python(k): to_python(v) for k, v in mapping._data.items()}
    raise mirrors.TypeError(
        f"#{selector} expects a mapping, got {article(type(value).__name__)}"
    )


# What `str.translate` reads: a lookup by ordinal answering a character, an
# ordinal or `None`. The casts below say so for the values, which CPython
# checks itself (`character mapping must return integer, None or str`).
type TranslationTable = Mapping[int, str | int | None] | Sequence[str | int | None]


def _mapped(value: object) -> object:
    """What a table answers for a character, a program's own `str` included."""
    native = to_python(value)
    return _faithful(value) if native is value else native


def translation_table(value: object, selector: str) -> TranslationTable:
    """A `Str.translate` table crossed to Python, or POOP's refusal.

    CPython looks each character's ordinal up in whatever `table` is, so a
    mapping and a sequence (`"abc".translate(["x", "y"])` reads positions) both
    serve, and anything else would answer `'int' object is not subscriptable` —
    the protocol `no_subscript` bans, about an argument the program never
    subscripted. A `Str` is a sequence too, and crosses as its own text.

    Elements cross like `a_mapping`'s values: a `List` of `Int` would otherwise
    reach `str.translate` as wrappers, which it refuses as neither integer,
    `None` nor `str`.
    """
    if isinstance(value, Str):
        return value._value
    if isinstance(value, (List, Tuple)):
        return cast("list[str | int | None]", [to_python(item) for item in value])
    # Asked for each character as it is met, as Python asks (ADR 301).
    if is_lookup(value):
        return cast("Mapping[int, str | int | None]", Lookup(value, _mapped))
    raise mirrors.TypeError(
        f"#{selector} expects a mapping or a sequence, "
        f"got {article(type(value).__name__)}"
    )


def a_collection(value: object, selector: str) -> Iterable[Object]:
    """`value` when it can be walked, else POOP's refusal.

    `zip`, the set algebra, `join`, `extend`, `update` and `fromkeys` take
    anything with elements, and left to CPython a scalar would answer `'int'
    object is not iterable`. "Iterable" is the protocol
    `no_iter` bans, and POOP has no such word — what it has is "a collection",
    the word a spread into a literal already refuses with.
    """
    if isinstance(value, Iterable):
        return value
    raise mirrors.TypeError(
        f"#{selector} expects a collection, got {article(type(value).__name__)}"
    )


def a_pair(value: object, selector: str) -> Iterable[Object]:
    """One entry of a collection of key/value pairs, or POOP's refusal.

    `d.update([1])` passes `a_collection` — it was handed one — and CPython
    would then answer `object is not iterable` about the element, with no
    subject at all.
    """
    if isinstance(value, Iterable):
        return value
    raise mirrors.TypeError(
        f"#{selector} expects key/value pairs, "
        f"got {article(type(value).__name__)} among them"
    )


def byte_source(value: object, selector: str) -> Buffer:
    """What `from_bytes` reads its bytes from, or POOP's refusal.

    `bytes_like` for a message that also takes any iterable of ints, as
    `int.from_bytes([1, 2])` does. Left to CPython, anything else would answer
    `cannot convert 'int' object to bytes` — and a collection of the wrong
    things would answer about an element, in the same words `max_split`
    replaces.
    """
    raw = _faithful(value)
    # Only a collection is read as one: `bytes(5)` is five zero bytes, not a
    # refusal, so an int goes straight to the refusal below.
    if isinstance(raw, Iterable):
        try:
            return bytes(raw)
        except TypeError:
            pass
    return bytes_like(value, selector)


def _opt_stop(bound: int | None, end: int) -> int:
    """`bound`, or the whole length when it was absent.

    `list.index` — unlike `str.index` — takes no `None` bound, so a missing
    `stop` becomes the receiver's length. `a_bound` has already unwrapped
    POOP's `none` to Python's `None` by the time this reads it.
    """
    return end if bound is None else bound
