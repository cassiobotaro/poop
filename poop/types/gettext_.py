"""`Gettext`, the injected class that mirrors part of Python's `gettext` module.

Built as `Locale` is
(`doc/adr/0166-gettext-is-an-injected-class-mirroring-part-of-the-gettext-module.md`):
the functions over the global domain are messages of the class, and
`NullTranslations` and `GNUTranslations` are POOP types reached through it,
which answer the methods Python's have. A catalog is read from a `.mo` file
on disk with no sandbox (ADR 111), or from a `File` opened as bytes.
`install` binds `_` into Python's builtins, which a POOP program cannot reach,
and is left out.
"""

import gettext as _gettext
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import a_collection, an_int
from poop.types._bridge import to_poop
from poop.types._hooked import begun, crossing, past, stands_for
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent, as_flag
from poop.types.dict import Dict
from poop.types.file import File
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import _mirrored, a_segment
from poop.types.string import Str
lazy from poop.types.boolean import Boolean

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Callable

    from poop.types.int import Int
    from poop.types.none import NoneClass

    type Flag = Boolean | bool


def _answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — gettext answers many kinds
    """`fn`'s answer, with a failure raised as its mirror.

    A missing catalog is an `OSError` worded as `Path`'s are (`No translation
    file found for domain: 'app'`); a damaged one keeps `gettext`'s sentence
    (`Bad magic number`).
    """
    try:
        return fn(*args, **kwargs)
    except OSError as exc:
        reraise_programs_own(exc)
        raise _mirrored(exc) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


def _text(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str, got {article(type(value).__name__)}"
    )


def _optional_text(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else _text(value, selector, role)


def _optional_dir(value: object, selector: str) -> str | pathlib.PurePath | None:
    return None if _is_absent(value) else a_segment(value, selector)


def _languages(value: object, selector: str) -> list[str] | None:
    if _is_absent(value):
        return None
    return [
        _text(item, selector, "languages") for item in a_collection(value, selector)
    ]


def _flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def _count(value: object, selector: str) -> int:
    return an_int(value, selector, "n")


def _translations(native: _gettext.NullTranslations) -> NullTranslations:
    if (own := stands_for(native)) is not None:
        return own
    if isinstance(native, _gettext.GNUTranslations):
        return GNUTranslations._of(native)
    return NullTranslations._of(native)


def _seen(native: object) -> object:
    if isinstance(native, _gettext.NullTranslations):
        return _translations(native)
    return to_poop(native)


# What a catalog asks the ones behind it, and itself, for.
_HOOKS = {
    name: crossing(name, _seen)
    for name in ("add_fallback", "gettext", "ngettext", "npgettext", "pgettext")
}


class NullTranslations(Object, name="NullTranslations"):
    """A catalog that translates nothing: `Gettext.NullTranslations()`.

    The base `translation` falls back to, and what a `GNUTranslations`
    extends; `add_fallback` chains one catalog behind another.
    """

    __slots__ = ("_native",)

    _native: _gettext.NullTranslations

    def __init__(self, fp: object = None) -> None:
        _answer(
            begun(self, _gettext.NullTranslations, _HOOKS),
            _file(fp, type(self).__name__),
        )

    @classmethod
    def _of(cls, native: _gettext.NullTranslations) -> NullTranslations:
        catalog = object.__new__(cls)
        catalog._native = native
        return catalog

    def gettext(self, message: Str) -> Str:
        return Str(past(self._native).gettext(_text(message, "gettext", "message")))

    def ngettext(self, singular: Str, plural: Str, n: Int | int) -> Str:
        return Str(
            past(self._native).ngettext(
                _text(singular, "ngettext", "singular"),
                _text(plural, "ngettext", "plural"),
                _count(n, "ngettext"),
            )
        )

    def pgettext(self, context: Str, message: Str) -> Str:
        return Str(
            past(self._native).pgettext(
                _text(context, "pgettext", "context"),
                _text(message, "pgettext", "message"),
            )
        )

    def npgettext(self, context: Str, singular: Str, plural: Str, n: Int | int) -> Str:
        return Str(
            past(self._native).npgettext(
                _text(context, "npgettext", "context"),
                _text(singular, "npgettext", "singular"),
                _text(plural, "npgettext", "plural"),
                _count(n, "npgettext"),
            )
        )

    def add_fallback(self, fallback: NullTranslations) -> NoneClass:
        if not isinstance(fallback, NullTranslations):
            raise mirrors.TypeError(
                "#add_fallback expects translations, "
                f"got {article(type(fallback).__name__)}"
            )
        past(self._native).add_fallback(fallback._native)
        return none

    def info(self) -> Dict:
        found = Dict()
        for key, value in self._native.info().items():
            found.at_put(Str(key), Str(value))
        return found

    def charset(self) -> Str | NoneClass:
        found = self._native.charset()
        return none if found is None else Str(found)

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class GNUTranslations(NullTranslations, name="GNUTranslations"):
    """A catalog read from a `.mo` file: `Gettext.GNUTranslations(f)`."""

    __slots__ = ()

    def __init__(self, fp: object = None) -> None:
        if _is_absent(fp):
            raise mirrors.TypeError(
                "#GNUTranslations expects a file opened as bytes, got nothing"
            )
        _answer(
            begun(self, _gettext.GNUTranslations, _HOOKS), _file(fp, "GNUTranslations")
        )


def _file(value: object, selector: str) -> object:
    if _is_absent(value):
        return None
    if isinstance(value, File) and value._binary:
        return value._file
    raise mirrors.TypeError(
        f"#{selector} expects a file opened as bytes, "
        f"got {article(type(value).__name__)}"
    )


@final
class Gettext(Object, name="Gettext"):
    """Python's `gettext`, as a class: `Gettext.translation("app", "locale")`.

    Every name in Python 3.15's `_gettext.__all__` but `install` (ADR 166).
    `tests/test_types/test_gettext.py` holds the class to the rest, so a name
    a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    NullTranslations = NullTranslations
    GNUTranslations = GNUTranslations

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Gettext has no instances — send its functions to the class, "
            'as in Gettext.translation("app", "locale")'
        )

    # Catalogs.

    @staticmethod
    def translation(
        domain: Str,
        localedir: object = None,
        languages: object = None,
        fallback: Flag = False,
    ) -> NullTranslations:
        return _translations(
            _answer(
                _gettext.translation,
                _text(domain, "translation", "domain"),
                _optional_dir(localedir, "translation"),
                _languages(languages, "translation"),
                fallback=_flag(fallback, "translation", "fallback"),
            )
        )

    @staticmethod
    def Catalog(
        domain: Str,
        localedir: object = None,
        languages: object = None,
        fallback: Flag = False,
    ) -> NullTranslations:
        return _translations(
            _answer(
                _gettext.translation,
                _text(domain, "Catalog", "domain"),
                _optional_dir(localedir, "Catalog"),
                _languages(languages, "Catalog"),
                fallback=_flag(fallback, "Catalog", "fallback"),
            )
        )

    @staticmethod
    def find(
        domain: Str,
        localedir: object = None,
        languages: object = None,
        all: Flag = False,  # noqa: A002 — gettext's own parameter
    ) -> object:
        args = (
            _text(domain, "find", "domain"),
            _optional_dir(localedir, "find"),
            _languages(languages, "find"),
        )
        found: str | list[str] | None = (
            _gettext.find(*args, all=True)
            if _flag(all, "find", "all")
            else _gettext.find(*args)
        )
        if found is None:
            return none
        if isinstance(found, list):
            return List(*(Str(path) for path in found))
        return Str(found)

    # The global domain.

    @staticmethod
    def textdomain(domain: object = None) -> Str:
        return Str(_gettext.textdomain(_optional_text(domain, "textdomain", "domain")))

    @staticmethod
    def bindtextdomain(domain: Str, localedir: object = None) -> Str:
        found = _gettext.bindtextdomain(
            _text(domain, "bindtextdomain", "domain"),
            _optional_dir(localedir, "bindtextdomain"),
        )
        return Str(str(found))

    @staticmethod
    def gettext(message: Str) -> Str:
        return Str(_gettext.gettext(_text(message, "gettext", "message")))

    @staticmethod
    def dgettext(domain: Str, message: Str) -> Str:
        return Str(
            _gettext.dgettext(
                _text(domain, "dgettext", "domain"),
                _text(message, "dgettext", "message"),
            )
        )

    @staticmethod
    def ngettext(singular: Str, plural: Str, n: Int | int) -> Str:
        return Str(
            _gettext.ngettext(
                _text(singular, "ngettext", "singular"),
                _text(plural, "ngettext", "plural"),
                _count(n, "ngettext"),
            )
        )

    @staticmethod
    def dngettext(domain: Str, singular: Str, plural: Str, n: Int | int) -> Str:
        return Str(
            _gettext.dngettext(
                _text(domain, "dngettext", "domain"),
                _text(singular, "dngettext", "singular"),
                _text(plural, "dngettext", "plural"),
                _count(n, "dngettext"),
            )
        )

    @staticmethod
    def pgettext(context: Str, message: Str) -> Str:
        return Str(
            _gettext.pgettext(
                _text(context, "pgettext", "context"),
                _text(message, "pgettext", "message"),
            )
        )

    @staticmethod
    def dpgettext(domain: Str, context: Str, message: Str) -> Str:
        return Str(
            _gettext.dpgettext(
                _text(domain, "dpgettext", "domain"),
                _text(context, "dpgettext", "context"),
                _text(message, "dpgettext", "message"),
            )
        )

    @staticmethod
    def npgettext(context: Str, singular: Str, plural: Str, n: Int | int) -> Str:
        return Str(
            _gettext.npgettext(
                _text(context, "npgettext", "context"),
                _text(singular, "npgettext", "singular"),
                _text(plural, "npgettext", "plural"),
                _count(n, "npgettext"),
            )
        )

    @staticmethod
    def dnpgettext(
        domain: Str, context: Str, singular: Str, plural: Str, n: Int | int
    ) -> Str:
        return Str(
            _gettext.dnpgettext(
                _text(domain, "dnpgettext", "domain"),
                _text(context, "dnpgettext", "context"),
                _text(singular, "dnpgettext", "singular"),
                _text(plural, "dnpgettext", "plural"),
                _count(n, "dnpgettext"),
            )
        )
