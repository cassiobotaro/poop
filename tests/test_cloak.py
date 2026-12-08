"""No wrapper leaks its internal class name through `__qualname__`.

The cloak covered `__name__` and `__module__`, and CPython prefers
`__qualname__` in several of its own messages — including Python 3.14's
unhashable-key error, which put both spellings in one sentence:

    {[1]: 2}  ->  cannot use 'List' as a dict key (unhashable type: 'list')

Sweeping every class is the point: a per-wrapper assertion says nothing about
the next wrapper, and this leak reached all of them at once.
"""

import importlib
import inspect
import pkgutil

import pytest

import poop.types
from poop import Interpreter
from poop.errors import ExecutionError
from poop.transformers import DEFAULT_NAMESPACE
from poop.types.csv_dialect import SETTINGS, Dialect, Sniffer
from poop.types.csv_rows import DictReader, DictWriter, Reader, Writer
from poop.types.decimal_context import Context
from poop.types.meta import PoopMeta


def _classes() -> list[type]:
    """Every POOP class, found through the metaclass every one of them shares.

    `__module__` cannot select them — the cloak sets it to `builtins`, which is
    where the real ones live too — and `inspect.getfile` refuses a class that
    claims to be a builtin. `PoopMeta` is the one mark the cloak does not touch.
    """
    found: dict[int, type] = {}
    for info in pkgutil.iter_modules(poop.types.__path__):
        module = importlib.import_module(f"poop.types.{info.name}")
        for _, cls in inspect.getmembers(module, inspect.isclass):
            if isinstance(cls, PoopMeta):
                found[id(cls)] = cls
    return sorted(found.values(), key=lambda cls: (cls.__name__, id(cls)))


_PATH_FIELDS = frozenset(
    {
        "name",
        "suffix",
        "suffixes",
        "stem",
        "parent",
        "parents",
        "parts",
        "anchor",
        "drive",
        "root",
    }
)
_PYTHON_ATTRIBUTES: dict[str, frozenset[str]] = {
    "PurePath": _PATH_FIELDS,
    "File": frozenset({"closed", "name", "mode", "encoding"}),
    "stat_result": frozenset(
        {
            "st_mode",
            "st_ino",
            "st_dev",
            "st_nlink",
            "st_uid",
            "st_gid",
            "st_size",
            "st_atime",
            "st_mtime",
            "st_ctime",
            "st_atime_ns",
            "st_mtime_ns",
            "st_ctime_ns",
        }
    ),
    # The `collections` types' data attributes
    # (`doc/adr/0114-collections-is-injected-as-the-names-a-program-imports-from-it.md`).
    "deque": frozenset({"maxlen"}),
    "defaultdict": frozenset({"default_factory"}),
    "ChainMap": frozenset({"maps", "parents"}),
}


@pytest.mark.parametrize(
    ("index", "cls"),
    list(enumerate(_classes())),
    # Names repeat — Boolean and both singletons all answer `bool` — so the
    # index keeps the ids unique without hiding which class failed.
    ids=lambda arg: arg.__name__ if isinstance(arg, type) else str(arg),
)
def test_qualname_matches_name(index: int, cls: type) -> None:
    assert cls.__qualname__ == cls.__name__


def test_sweep_reaches_the_wrappers() -> None:
    """A collector that stopped finding classes would report a clean run."""
    assert len(_classes()) > 40


def test_unhashable_key_message_names_no_wrapper() -> None:
    """CPython composes this one out of `__qualname__`, so it is the witness."""
    with pytest.raises(ExecutionError, match="cannot use 'list' as a dict key"):
        Interpreter().run_source("d = {[1]: 2}")


def test_unhashable_element_message_names_no_wrapper() -> None:
    with pytest.raises(ExecutionError, match="cannot use 'list' as a set element"):
        Interpreter().run_source("s = {[1]}")


# --- the same leak one frame in: the *function's* qualname ---
#
# CPython builds a call-signature error out of `__qualname__` on the function,
# frozen when the class body ran and untouched by the class-level cloak. So
# every wrong-arity message in the language answered in POOP's internal
# vocabulary — `Str.upper()`, `List.append()`, `Dict.__init__()` — and a method
# reached through a mixin leaked a *private* name, `_IterableMixin.map()`,
# which is exactly what `_reject_private` refuses to hand out.


def _own_functions(cls: type) -> list[tuple[str, object]]:
    # A function a base also holds is the base's: `enum.EnumType` copies the
    # mixed-in type's `__repr__` into an enum class.
    inherited = {
        id(getattr(entry, "__func__", entry))
        for base in cls.__mro__[1:]
        for entry in vars(base).values()
    }
    owned = (
        (name, getattr(attr, "__func__", attr)) for name, attr in vars(cls).items()
    )
    return [(name, fn) for name, fn in owned if id(fn) not in inherited]


@pytest.mark.parametrize(
    ("index", "cls"),
    list(enumerate(_classes())),
    ids=lambda arg: arg.__name__ if isinstance(arg, type) else str(arg),
)
def test_own_functions_answer_the_cloaked_class_name(index: int, cls: type) -> None:
    # The owner half only. An alias (`__repr__ = __str__`) binds one function
    # under two names, and the cloak renames it after the function's own
    # `__name__` — the binding it is defined as, which is the one CPython
    # reports. What must never differ is the class part.
    for _, fn in _own_functions(cls):
        if inspect.isfunction(fn):
            assert fn.__qualname__.startswith(f"{cls.__qualname__}.")


def test_no_class_answers_a_private_name() -> None:
    # A wrong-arity message is built from the owning function's qualname, so a
    # shared base left uncloaked blames itself — `_IteratorBase.iter()` did.
    assert [cls for cls in _classes() if cls.__qualname__.startswith("_")] == []


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('"abc".upper(1)', "str.upper()"),
        ("[1].append()", "list.append()"),
        ('{"a": 1}.at()', "dict.at()"),
        ("{1}.add()", "set.add()"),
        ("(1).round(1, 2)", "int.round()"),
        # `dict(1, 2, 3)` used to sit here, blaming `dict.__init__()`: a
        # constructor call fell through to the class binding when the converter
        # could not take its arity. It reaches the converter now and is refused
        # in POOP's words — see `test_transformers/test_constructor_arity.py`.
        # Inherited from a mixin, which owns no builtin name of its own. The
        # mixin is cloaked as `object`, and these used to blame `object.next()`
        # — a name a program can write, for a class that does not answer
        # `#next`. `_MethodBlock` names the receiver's builtin at the call,
        # which is what CPython names for a type that defines its own method.
        ("[1].iter().next(1, 2)", "list_iterator.next()"),
        ('{"a": 1}.keys().len(1)', "dict_keys.len()"),
        # Owned by `_IteratorBase`, which was left uncloaked and blamed itself.
        ("[1].iter().iter(1)", "list_iterator.iter()"),
        # `range`, `int`, `float`, `bool` and `enumerate` used to sit here for
        # the same reason `dict` did: the cloak made CPython's arity message
        # name `range()` instead of `_poop_range()`. All five (and `zip`,
        # `object`, `slice`) were given the guard the other ten already had, so
        # none of them reaches CPython's call machinery any more — see
        # `test_transformers/test_constructor_arity.py`.
    ],
)
def test_arity_errors_name_no_internal_spelling(source: str, expected: str) -> None:
    with pytest.raises(ExecutionError) as caught:
        Interpreter().run_source(source)
    message = str(caught.value)
    assert expected in message
    assert "_poop_" not in message


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Foo.name(5)", "Foo.name()"),
        ("Foo.print(1, 2, 3)", "Foo.print()"),
        ("Foo.has_attr()", "Foo.has_attr()"),
    ],
)
def test_class_side_arity_errors_name_no_internal_spelling(
    source: str, expected: str
) -> None:
    # `cloak` renames the functions in `vars(cls)`, but a `class_side`
    # descriptor keeps its function in `_fn` and `PoopMeta` is never cloaked at
    # all — so the class side, a documented user-facing surface, answered
    # `PoopMeta.name() takes 1 positional argument but 2 were given`. `PoopMeta`
    # is a name a program cannot write and cannot reach. The cloak gave the
    # bare message name; `_MethodBlock` adds the class at the call, as
    # CPython's `int.mro(1)` names `int`.
    with pytest.raises(ExecutionError) as caught:
        Interpreter().run_source(f"class Foo(Object):\n    pass\n{source}\n")
    message = str(caught.value)
    assert expected in message
    assert "PoopMeta" not in message
    assert "_poop_" not in message


def test_namespace_helpers_carry_no_reserved_prefix() -> None:
    """The sweep behind the table above: every binding, not the sampled ones."""
    for key, value in DEFAULT_NAMESPACE.items():
        if inspect.isfunction(value):
            assert not value.__qualname__.startswith("_poop_"), key
            assert "<locals>" not in value.__qualname__, key


# --- and the shape one step further out: an operation that is not a message ---


# Python's data attributes of the five `datetime` types, attributes in POOP
# too (`doc/adr/0101-datetime-types-are-injected-under-their-own-names.md`).
_DATETIME_FIELDS = frozenset(
    {
        "year",
        "month",
        "day",
        "hour",
        "minute",
        "second",
        "microsecond",
        "fold",
        "tzinfo",
        "days",
        "seconds",
        "microseconds",
    }
)

_DATETIME_TYPES = frozenset({"Date", "Time", "DateTime", "TimeDelta"})

# What `csv`'s objects hold as data attributes, attributes in POOP too
# (`doc/adr/0116-csv-is-an-injected-class-mirroring-the-csv-module.md`).
_CSV_ATTRIBUTES: dict[type, frozenset[str]] = {
    Dialect: frozenset(SETTINGS),
    Reader: frozenset({"line_num", "dialect"}),
    Writer: frozenset({"dialect"}),
    DictReader: frozenset({"fieldnames", "restkey", "restval", "line_num", "dialect"}),
    DictWriter: frozenset({"fieldnames", "restval", "extrasaction"}),
    Sniffer: frozenset({"preferred"}),
}

_CONTEXT_ATTRIBUTES = frozenset(
    {"prec", "rounding", "Emin", "Emax", "capitals", "clamp", "flags", "traps"}
)


@pytest.mark.parametrize(
    ("index", "cls"),
    list(enumerate(_classes())),
    ids=lambda arg: arg.__name__ if isinstance(arg, type) else str(arg),
)
def test_no_public_member_is_a_property(index: int, cls: type) -> None:
    """A `@property` makes an operation an attribute access, not a message.

    `Int.numerator`, `Float.real`, `Complex.imag` and `Range.start` were
    getters, so `(5).numerator()` — the spelling every neighbour in the same
    file uses, `Int.conjugate()`, `Slice.start()` — answered `'int' object is
    not callable`. The class-side data descriptors in `poop/types/meta.py`
    live on the metaclass and are out of this sweep by construction.

    A `Context`'s settings, `flags` and `traps` are the exception: Python
    assigns them (`getcontext().prec = 6`), and POOP keeps that spelling
    (`doc/adr/0097-decimal-is-the-decimal-type-and-carries-the-decimal-module.md`).
    """
    for name, attr in vars(cls).items():
        if cls is Context and name in _CONTEXT_ATTRIBUTES:
            continue
        if name in _CSV_ATTRIBUTES.get(cls, frozenset()):
            continue
        if cls.__name__ in _DATETIME_TYPES and name in _DATETIME_FIELDS:
            continue
        # Python's data attributes are attributes, as in Python; the rule
        # that replaces this test lands in its own change.
        if (
            cls.__name__ in _PYTHON_ATTRIBUTES
            and name in _PYTHON_ATTRIBUTES[cls.__name__]
        ):
            continue
        if not name.startswith("_"):
            assert not isinstance(attr, property), f"{cls.__qualname__}.{name}"


# Every shared mixin is cloaked too: `_Mixin.__init_subclass__` names one
# `object` unless the class keyword says better, so no wrong-arity sentence
# can blame a `_SomethingMixin`. `_SetAlgebraMixin` used to sit outside
# `_Mixin` and was the one left uncloaked.


def _mixins() -> list[type]:
    from poop.types._mixin import _Mixin  # noqa: PLC0415 — a test's local

    found: dict[int, type] = {}
    for info in pkgutil.iter_modules(poop.types.__path__):
        module = importlib.import_module(f"poop.types.{info.name}")
        for _, cls in inspect.getmembers(module, inspect.isclass):
            if (
                issubclass(cls, _Mixin)
                and cls is not _Mixin
                and not isinstance(cls, PoopMeta)
            ):
                found[id(cls)] = cls
    return sorted(found.values(), key=lambda cls: (cls.__qualname__, id(cls)))


@pytest.mark.parametrize(
    ("index", "cls"),
    list(enumerate(_mixins())),
    ids=lambda arg: arg.__name__ if isinstance(arg, type) else str(arg),
)
def test_every_mixin_is_cloaked(index: int, cls: type) -> None:
    assert cls.__module__ == "builtins"
    assert not cls.__name__.startswith("_")
    assert cls.__qualname__ == cls.__name__


def test_the_mixin_sweep_reaches_the_set_algebra() -> None:
    from poop.types._set_algebra import _SetAlgebraMixin  # noqa: PLC0415 — a test's local

    assert _SetAlgebraMixin in _mixins()
    assert _SetAlgebraMixin.__name__ == "object"
