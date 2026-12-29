"""`Webbrowser`, the injected class that mirrors Python's `webbrowser` module.

Built as `Netrc` is
(`doc/adr/0203-webbrowser-is-an-injected-class-mirroring-the-webbrowser-module.md`):
`open`, `open_new`, `open_new_tab`, `get` and `register` are messages of the
class, `Error` the mirror `except_` catches, and `get` answers a `BaseBrowser`
that wraps Python's controller. A URL is handed to the user's browser with no
sandbox, as `Subprocess` runs a program (ADR 194). `register` takes a
controller `get` answered, never a class: a program has no controller class
of its own to give.
"""

import webbrowser
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent, as_flag
from poop.types.boolean import Boolean, to_boolean
from poop.types.exceptions import module_mirror
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass


Error = module_mirror(webbrowser.Error, "Exception")


def _text(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str, got {article(type(value).__name__)}"
    )


def _url(value: object, selector: str) -> str:
    return _text(value, selector, "url")


def _flag(value: object, selector: str, role: str, default: bool) -> bool:
    if _is_absent(value):
        return default
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def _new(value: object) -> int:
    return an_int(value, "open", "new")


def _located[R](fn: Callable[[], R]) -> R:
    """`fn`'s answer, with a failure raised as its mirror.

    `webbrowser.Error` for a browser that cannot be found or a `new` it does
    not take, and `ValueError` for a URL a browser refuses before it runs:
    `Invalid URL (leading dash disallowed)`, which would read as an option.
    """
    try:
        return fn()
    except webbrowser.Error as exc:
        reraise_programs_own(exc)
        raise Error(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


@final
class BaseBrowser(Object, name="BaseBrowser"):
    """A browser `Webbrowser.get` found: `Webbrowser.get().open(url)`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: webbrowser.BaseBrowser

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "BaseBrowser has no constructor — Webbrowser.get answers one"
        )

    @classmethod
    def _of(cls, native: webbrowser.BaseBrowser) -> BaseBrowser:
        browser = object.__new__(cls)
        browser._native = native
        return browser

    @property
    def name(self) -> Str:
        return Str(self._native.name)

    def open(self, url: object, new: object = 0, autoraise: object = True) -> Boolean:
        address = _url(url, "open")
        where = _new(new)
        raise_ = _flag(autoraise, "open", "autoraise", True)
        return to_boolean(_located(lambda: self._native.open(address, where, raise_)))

    def open_new(self, url: object) -> Boolean:
        address = _url(url, "open_new")
        return to_boolean(_located(lambda: self._native.open_new(address)))

    def open_new_tab(self, url: object) -> Boolean:
        address = _url(url, "open_new_tab")
        return to_boolean(_located(lambda: self._native.open_new_tab(address)))


@final
class Webbrowser(Object, name="Webbrowser"):
    """Python's `webbrowser`, as a class: `Webbrowser.open("https://python.org")`.

    Every name in Python 3.15's `webbrowser.__all__`.
    `tests/test_types/test_webbrowser.py` holds the class to it.
    """

    __slots__ = ()

    Error = Error

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Webbrowser has no instances — send its functions to the class, "
            'as in Webbrowser.open("https://python.org")'
        )

    @staticmethod
    def open(url: object, new: object = 0, autoraise: object = True) -> Boolean:
        address = _url(url, "open")
        where = _new(new)
        raise_ = _flag(autoraise, "open", "autoraise", True)
        return to_boolean(_located(lambda: webbrowser.open(address, where, raise_)))

    @staticmethod
    def open_new(url: object) -> Boolean:
        address = _url(url, "open_new")
        return to_boolean(_located(lambda: webbrowser.open_new(address)))

    @staticmethod
    def open_new_tab(url: object) -> Boolean:
        address = _url(url, "open_new_tab")
        return to_boolean(_located(lambda: webbrowser.open_new_tab(address)))

    @staticmethod
    def get(using: object = None) -> BaseBrowser:
        name = None if _is_absent(using) else _text(using, "get", "using")
        return BaseBrowser._of(_located(lambda: webbrowser.get(name)))

    @staticmethod
    def register(
        name: object,
        klass: object,
        instance: object = None,
        *,
        preferred: object = False,
    ) -> NoneClass:
        key = _text(name, "register", "name")
        if not _is_absent(klass):
            raise mirrors.TypeError(
                "#register's klass must be none — "
                "the browser to register is the instance, one #get answered"
            )
        if not isinstance(instance, BaseBrowser):
            raise mirrors.TypeError(
                "#register's instance must be a browser Webbrowser.get answered, "
                f"got {article(type(instance).__name__)}"
            )
        webbrowser.register(
            key,
            None,
            instance._native,
            preferred=_flag(preferred, "register", "preferred", False),
        )
        return none
