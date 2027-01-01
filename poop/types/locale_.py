"""`Locale`, the injected class that mirrors Python's `locale` module.

Built as `Math` is
(`doc/adr/0165-locale-is-an-injected-class-mirroring-the-locale-module.md`):
the categories and `CHAR_MAX` are attributes, `Error` is the class of its
failures, and every function is a message of the class, under `locale`'s
names and with `locale`'s parameters. `setlocale` changes the process's
locale, as Python's does.
"""

import locale
import warnings
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import a_block, a_collection, an_int
from poop.types._bridge import to_poop
from poop.types._conversion import real_of
from poop.types._lookup import Lookup, is_lookup
from poop.types._mapping import _MappingMixin
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._template_field import as_field, as_fields
from poop.types._unwrap import _is_absent, as_flag
from poop.types.exceptions import module_mirror
from poop.types.float import Float
from poop.types.int import Int
from poop.types.mapping_proxy import MappingProxy
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple
lazy from poop.types.boolean import Boolean

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.dict import Dict

    type Flag = Boolean | bool


Error = module_mirror(locale.Error, "Exception")


def _answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — locale answers many kinds
    """`fn`'s answer, with a failure raised as its mirror.

    `locale`'s sentences name the setting or the value (`unsupported locale
    setting`, `could not convert string to float: 'x'`), never a call, so
    they pass through unchanged (ADR 38).
    """
    try:
        return fn(*args, **kwargs)
    except locale.Error as exc:
        reraise_programs_own(exc)
        raise Error(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None


def _fitted(fn: Callable[..., str], f: str, val: object, *flags: bool) -> str:
    """`format_string`'s answer, with values that do not fit `f` refused.

    `locale` hands `f` and `val` to `%` a conversion at a time, so a value
    that does not fit is answered by the tuple or dict it was read from:
    `tuple index out of range` for one value too few, the bare key for a
    name `val` lacks. Each is worded as what the format asked of `val`. A
    conversion a value cannot take keeps Python's sentence (ADR 38), which
    names the conversion and the kind.
    """
    try:
        return _answer(fn, f, val, *flags)
    except IndexError as caught:
        reraise_programs_own(caught)
        raise mirrors.TypeError(
            f"#format_string's f has more conversions than val has values: {f!r}"
        ) from None
    except KeyError as exc:
        reraise_programs_own(exc)
        raise mirrors.KeyError(
            f"#format_string's f names {exc.args[0]!r}, which val does not hold"
        ) from None
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(str(exc)) from None


def _flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def _text(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str, got {article(type(value).__name__)}"
    )


def _number(value: object, selector: str) -> Any:  # noqa: ANN401 — a native real
    raw = real_of(value)
    if raw is not MISSING:
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects a number, got {article(type(value).__name__)}"
    )


def _pair(native: tuple[str | None, str | None]) -> Tuple:
    return Tuple(*(none if part is None else Str(part) for part in native))


@Mapping.register
class _Asked(Lookup):
    """A mapping as `format_string` tells one: every conversion is handed it whole."""

    __slots__ = ()


# CPython's refusals print it: `%d format: a real number is required, not dict`.
_Asked.__name__ = _Asked.__qualname__ = "dict"
_Asked.__module__ = "builtins"


def _formatted_value(value: object) -> object:
    """What `format_string`'s `%` reads: a mapping, a tuple of values, or one."""
    if isinstance(value, (_MappingMixin, MappingProxy)):
        return _Asked(value, as_field)
    if is_lookup(value):
        return Lookup(value, as_field)
    return as_fields(value)


# What `nl_langinfo` is asked for, which each system has its own of.
_LANGINFO = {
    name: Int(value)
    for name, value in vars(locale).items()
    if name.isupper() and isinstance(value, int) and name not in locale.__all__
}


@final
class Locale(Object, name="Locale"):
    """Python's `locale`, as a class: `Locale.setlocale(Locale.LC_ALL, "")`.

    Every name in Python 3.15's `locale.__all__`.
    `tests/test_types/test_locale.py` holds the class to it, so a name a later
    Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    LC_CTYPE = Int(locale.LC_CTYPE)
    LC_COLLATE = Int(locale.LC_COLLATE)
    LC_TIME = Int(locale.LC_TIME)
    LC_MONETARY = Int(locale.LC_MONETARY)
    LC_NUMERIC = Int(locale.LC_NUMERIC)
    LC_ALL = Int(locale.LC_ALL)
    LC_MESSAGES = Int(locale.LC_MESSAGES)
    CHAR_MAX = Int(locale.CHAR_MAX)

    Error = Error

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Locale has no instances — send its functions to the class, "
            'as in Locale.setlocale(Locale.LC_ALL, "")'
        )

    # The locale.

    @staticmethod
    def setlocale(category: Int | int, locale: object = None) -> Str:
        setting: str | tuple[str | None, str | None] | None
        if _is_absent(locale):
            setting = None
        else:
            raw = _faithful(locale)
            if isinstance(raw, str):
                setting = raw
            elif isinstance(locale, Tuple) and len(locale) == 2:
                language, encoding = (
                    None if _is_absent(part) else _text(part, "setlocale", "locale")
                    for part in locale
                )
                setting = (language, encoding)
            else:
                raise mirrors.TypeError(
                    "#setlocale's locale must be a str, a (language, encoding) "
                    f"tuple or none, got {article(type(locale).__name__)}"
                )
        return Str(
            _answer(
                globals()["locale"].setlocale,
                an_int(category, "setlocale", "category"),
                setting,
            )
        )

    @staticmethod
    def getlocale(category: Int | int = locale.LC_CTYPE) -> Tuple:
        return _pair(
            _answer(locale.getlocale, an_int(category, "getlocale", "category"))
        )

    @staticmethod
    def getdefaultlocale(envvars: object = None) -> Tuple:
        names = (
            ("LC_ALL", "LC_CTYPE", "LANG", "LANGUAGE")
            if _is_absent(envvars)
            else tuple(
                _text(v, "getdefaultlocale", "envvars")
                for v in a_collection(envvars, "getdefaultlocale")
            )
        )
        # Deprecated since Python 3.11, and the warning names Python's own
        # call site; the answer is what a program asked for.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            return _pair(_answer(locale.getdefaultlocale, names))

    @staticmethod
    def getencoding() -> Str:
        return Str(locale.getencoding())

    @staticmethod
    def getpreferredencoding(do_setlocale: Flag = True) -> Str:
        return Str(
            locale.getpreferredencoding(
                _flag(do_setlocale, "getpreferredencoding", "do_setlocale")
            )
        )

    @staticmethod
    def normalize(localename: Str) -> Str:
        return Str(locale.normalize(_text(localename, "normalize", "localename")))

    @staticmethod
    def localeconv() -> Dict:
        return to_poop(dict(locale.localeconv()))

    @staticmethod
    def nl_langinfo(key: Int | int) -> Str:
        """One text of the locale: `Locale.nl_langinfo(Locale.DAY_1)`."""
        return Str(_answer(locale.nl_langinfo, an_int(key, "nl_langinfo", "key")))

    # Text.

    @staticmethod
    def strcoll(os1: Str, os2: Str) -> Int:
        return Int(
            locale.strcoll(_text(os1, "strcoll", "os1"), _text(os2, "strcoll", "os2"))
        )

    @staticmethod
    def strxfrm(string: Str) -> Str:
        return Str(locale.strxfrm(_text(string, "strxfrm", "string")))

    # Numbers.

    @staticmethod
    def str(val: object) -> Str:
        return Str(locale.str(_number(val, "str")))

    @staticmethod
    def delocalize(string: Str) -> Str:
        return Str(locale.delocalize(_text(string, "delocalize", "string")))

    @staticmethod
    def localize(string: Str, grouping: Flag = False, monetary: Flag = False) -> Str:
        return Str(
            _answer(
                locale.localize,
                _text(string, "localize", "string"),
                _flag(grouping, "localize", "grouping"),
                _flag(monetary, "localize", "monetary"),
            )
        )

    @staticmethod
    def atof(string: Str, func: object = None) -> object:
        raw = _text(string, "atof", "string")
        if _is_absent(func):
            return Float(_answer(locale.atof, raw))
        # A block, or a class such as `Decimal`, that reads the number's text.
        return a_block(func, "atof", param="text")(Str(locale.delocalize(raw)))

    @staticmethod
    def atoi(string: Str) -> Int:
        return Int(_answer(locale.atoi, _text(string, "atoi", "string")))

    @staticmethod
    def format_string(
        f: Str,
        val: object,
        grouping: Flag = False,
        monetary: Flag = False,
    ) -> Str:
        return Str(
            _fitted(
                locale.format_string,
                _text(f, "format_string", "f"),
                _formatted_value(val),
                _flag(grouping, "format_string", "grouping"),
                _flag(monetary, "format_string", "monetary"),
            )
        )

    @staticmethod
    def currency(
        val: object,
        symbol: Flag = True,
        grouping: Flag = False,
        international: Flag = False,
    ) -> Str:
        return Str(
            _answer(
                locale.currency,
                _number(val, "currency"),
                _flag(symbol, "currency", "symbol"),
                _flag(grouping, "currency", "grouping"),
                _flag(international, "currency", "international"),
            )
        )


for _name, _value in _LANGINFO.items():
    type.__setattr__(Locale, _name, _value)
