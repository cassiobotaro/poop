"""`Dialect` and `Sniffer`, `csv.Dialect` and `csv.Sniffer` as POOP objects.

Reached as `Csv.Dialect`, `Csv.excel`, `Csv.excel_tab`, `Csv.unix_dialect` and
`Csv.Sniffer` (`doc/adr/0115-csv-is-an-injected-class-mirroring-the-csv-module.md`).
A Python program makes a dialect by subclassing one and overriding its class
attributes; a POOP program passes those attributes to the constructor, as
`TextWrapper`'s settings are passed (ADR 104): `Csv.excel(delimiter=";")`. The
eight settings are
read-only attributes, as on the dialect `csv` validates: fixed when it is made.
"""

import _csv
import copy
import csv
from typing import TYPE_CHECKING, Any, ClassVar, Self

from poop.types import mirrors
from poop.types._argument import a_text, an_int
from poop.types._hooked import begun, crossing, past
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unequal import programs_own
from poop.types._unwrap import _is_absent, as_flag
from poop.types.boolean import Boolean, to_boolean
from poop.types.exceptions import PoopExcMeta, module_mirror
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import NoneClass, none
from poop.types.object import Object
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Callable


# `csv.Error`, reached as `Csv.Error` only, as `Re.PatternError` is: kept out
# of the builtin table every program's namespace is built from.
Error = module_mirror(csv.Error, "Exception")

_NATIVE_ERRORS: tuple[tuple[type[Exception], type[Exception]], ...] = (
    (csv.Error, Error),
    (TypeError, mirrors.TypeError),
    (ValueError, mirrors.ValueError),
)

# The eight attributes of a `csv.Dialect`, in the order Python documents them.
SETTINGS = (
    "delimiter",
    "quotechar",
    "escapechar",
    "doublequote",
    "skipinitialspace",
    "lineterminator",
    "quoting",
    "strict",
)
_TEXTS = frozenset({"delimiter", "quotechar", "escapechar", "lineterminator"})
_BOOLS = frozenset({"doublequote", "skipinitialspace", "strict"})


def answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the answer is the native's
    """`fn`'s answer, with a refusal of `csv`'s raised as its mirror.

    `csv`'s sentences name the setting or the data, never a call (`"delimiter"
    must be a unicode character, not a string of length 2`, `unexpected end of
    data`, `unknown dialect`), so they pass through unchanged (ADR 38). A POOP
    exception passes through untouched: a reader pulls lines from the
    program's own iterable, and what that raises is the program's.
    """
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        # Text the file's encoding cannot read is its own kind (ADR 302).
        if isinstance(type(exc), PoopExcMeta) or isinstance(exc, UnicodeError):
            raise
        for native, mirror in _NATIVE_ERRORS:
            if isinstance(exc, native):
                raise mirror(str(exc)) from None
        raise


def settings(selector: str, given: dict[str, object]) -> dict[str, object]:
    """The native settings behind the keywords a program wrote, each guarded.

    `none` is a value here, as `None` is in Python: `quotechar=None` is how a
    dialect says it quotes nothing. A wrong kind is refused in POOP's words; a
    wrong value is left to `csv`, which refuses it in its own.
    """
    natives: dict[str, object] = {}
    for name, value in given.items():
        if name not in SETTINGS:
            raise mirrors.TypeError(f"#{selector} has no setting named {name}")
        if _is_absent(value):
            natives[name] = None
        elif name in _TEXTS:
            natives[name] = a_text(value, selector, name, "")
        elif name in _BOOLS:
            flag = as_flag(value)
            if flag is None:
                raise mirrors.TypeError(
                    f"#{selector}'s {name} must be a bool, "
                    f"got {article(type(value).__name__)}"
                )
            natives[name] = flag
        else:
            natives[name] = an_int(value, selector, name)
    return natives


def _declared(cls: type[Dialect]) -> dict[str, object]:
    """The settings a program's dialect class writes in its body, as in Python:
    `class Semi(Csv.excel): delimiter = ";"`."""
    return {name: getattr(cls, name) for name in SETTINGS if programs_own(cls, name)}


class Dialect(Object, name="Dialect"):
    """A dialect: `Csv.excel(delimiter=";")`, `Csv.get_dialect("unix")`.

    `Csv.Dialect` has no defaults, as Python's has none: every setting is
    written, as a keyword or in a subclass's body. `excel`, `excel_tab` and
    `unix_dialect` carry Python's, and take the ones a program overrides.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: _csv.Dialect
    _base: ClassVar[type[csv.Dialect]] = csv.Dialect

    def __init__(self, **given: object) -> None:
        declared = _declared(type(self))
        natives = settings(type(self).__name__, {**declared, **given})
        for name in declared.keys() & given.keys():
            # The class's own value would answer the read otherwise.
            setattr(self, name, given[name])
        native_class = type(type(self).__name__, (self._base,), natives)
        self._native = _csv.Dialect(answer(native_class))

    # `_csv` copies no dialect of its own, and none changes once it is made: a
    # copy holds the same one.

    def __copy__(self) -> Self:
        return self._twin(lambda state: state)

    def __deepcopy__(self, memo: dict[int, Any]) -> Self:
        return self._twin(lambda state: copy.deepcopy(state, memo))

    def _twin(self, copied: Callable[[Any], Any]) -> Self:
        twin = object.__new__(type(self))
        twin._native = self._native
        if hasattr(self, "__dict__"):
            vars(twin).update(copied(vars(self)))
        return twin

    @classmethod
    def _of(cls, native: object) -> Dialect:
        """The POOP dialect over one `csv` answered: an instance, or a class."""
        dialect = object.__new__(Dialect)
        dialect._native = answer(_csv.Dialect, native)
        return dialect

    @property
    def delimiter(self) -> Str:
        return Str(self._native.delimiter)

    @property
    def quotechar(self) -> Str | NoneClass:
        char = self._native.quotechar
        return none if char is None else Str(char)

    @property
    def escapechar(self) -> Str | NoneClass:
        char = self._native.escapechar
        return none if char is None else Str(char)

    @property
    def doublequote(self) -> Boolean:
        return to_boolean(self._native.doublequote)

    @property
    def skipinitialspace(self) -> Boolean:
        return to_boolean(self._native.skipinitialspace)

    @property
    def lineterminator(self) -> Str:
        return Str(self._native.lineterminator)

    @property
    def quoting(self) -> Int:
        return Int(self._native.quoting)

    @property
    def strict(self) -> Boolean:
        return to_boolean(self._native.strict)

    def __str__(self) -> str:
        # The settings that differ from the class's own defaults; `Dialect`
        # has none, so it shows all eight.
        base = None if self._base is csv.Dialect else _csv.Dialect(self._base)
        shown = [
            f"{name}={getattr(self._native, name)!r}"
            for name in SETTINGS
            if base is None or getattr(self._native, name) != getattr(base, name)
        ]
        return f"{type(self).__name__}({', '.join(shown)})"

    def __repr__(self) -> str:
        return str(self)


class excel(Dialect, name="excel"):  # noqa: N801 — Python's name
    """Excel's comma-separated dialect, `csv`'s default."""

    __slots__ = ()
    _base = csv.excel


class excel_tab(excel, name="excel_tab"):  # noqa: N801 — Python's name
    """Excel's tab-separated dialect."""

    __slots__ = ()
    _base = csv.excel_tab


class unix_dialect(Dialect, name="unix_dialect"):  # noqa: N801 — Python's name
    """The dialect of files made on Unix: `\\n` ends a line, every field quoted."""

    __slots__ = ()
    _base = csv.unix_dialect


def _described(value: object) -> dict[str, object] | None:
    """The settings a program's own object or class holds, or `None` for no dialect.

    `csv` reads the attributes off whatever it is given, and takes a default for
    each one that is missing.
    """
    given = {name: getattr(value, name) for name in SETTINGS if _holds(value, name)}
    return given or None


def _holds(value: object, name: str) -> bool:
    cls = value if isinstance(value, type) else type(value)
    return programs_own(cls, name) or name in getattr(value, "__dict__", ())


def native_dialect(value: object, selector: str) -> object:
    """The native dialect or dialect name behind `value`, or POOP's refusal.

    Absent is `None`, for which `csv` reads the keywords over its own defaults,
    `excel`'s: `quotechar=None` with no dialect also quotes nothing. A dialect class (`Csv.excel`) stands
    for one with its defaults, as Python's does.
    """
    if _is_absent(value):
        return None
    if isinstance(value, Dialect):
        return value._native
    if isinstance(value, type) and issubclass(value, Dialect):
        return value()._native
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    if (described := _described(value)) is not None:
        natives = settings(selector, described)
        return answer(_csv.Dialect, type("dialect", (), natives))
    raise mirrors.TypeError(
        f"#{selector}'s dialect must be a Dialect or its name, "
        f"got {article(type(value).__name__)}"
    )


def _each(value: object) -> list[object]:
    try:
        return list(value)  # ty: ignore[invalid-argument-type]
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(
            f"#Sniffer's preferred must be a list, got {article(type(value).__name__)}"
        ) from None


# `has_header` sniffs the sample first.
_SNIFFER_HOOKS = {
    "sniff": crossing("sniff", sent=lambda found: native_dialect(found, "has_header"))
}


class Sniffer(Object, name="Sniffer"):
    """Guesses a sample's dialect: `Csv.Sniffer().sniff("a;b\\n1;2\\n")`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(self) -> None:
        begun(self, csv.Sniffer, _SNIFFER_HOOKS)()

    def sniff(self, sample: Str, delimiters: Str | NoneClass | None = None) -> Dialect:
        text = a_text(sample, "sniff", "sample", "")
        chars = (
            None
            if _is_absent(delimiters)
            else a_text(delimiters, "sniff", "delimiters", "")
        )
        return Dialect._of(answer(past(self._native).sniff, text, chars))

    def has_header(self, sample: Str) -> Boolean:
        text = a_text(sample, "has_header", "sample", "")
        return to_boolean(answer(past(self._native).has_header, text))

    @property
    def preferred(self) -> List:
        return List(*(Str(char) for char in self._native.preferred))

    @preferred.setter
    def preferred(self, chars: object) -> None:
        self._native.preferred = [
            a_text(char, "Sniffer", "preferred", "") for char in _each(chars)
        ]
