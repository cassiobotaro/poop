"""`Getpass`, the injected class that mirrors Python's `getpass` module.

Built as `Quopri` is
(`doc/adr/0189-getpass-is-an-injected-class-mirroring-the-getpass-module.md`):
the two functions are messages of the class, under `getpass`'s names and with
its parameters, and `GetPassWarning` is an attribute. `getpass` reads a line
from the terminal without echoing it; `getuser` answers the login name.
"""

import getpass
import warnings
from typing import TYPE_CHECKING, Never, cast, final

from poop.types import mirrors
from poop.types._filelike import filelike
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.none import NoneClass
from poop.types.object import Object
from poop.types.path_ import answer
from poop.types.string import Str

if TYPE_CHECKING:
    import io
    from typing import TextIO


GetPassWarning = module_mirror(getpass.GetPassWarning, "UserWarning")


def _prompt(value: object) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#getpass's prompt must be a str, got {article(type(value).__name__)}"
    )


def _stream(value: object) -> io.IOBase | None:
    if value is None or isinstance(value, NoneClass):
        return None
    if isinstance(value, File) and not value._binary:
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(
        "#getpass's stream must be a file opened as text, "
        f"got {article(type(value).__name__)}"
    )


def _echo_char(value: object) -> str | None:
    if value is None or isinstance(value, NoneClass):
        return None
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#getpass's echo_char must be a str, got {article(type(value).__name__)}"
    )


def _read(prompt: str, stream: io.IOBase | None, echo_char: str | None) -> str:
    # Without a terminal, `getpass` prints `Warning: Password input may be
    # echoed.` to the stream and also warns, and the warning's form names
    # `getpass.py` and its line. The printed line already tells the reader.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", getpass.GetPassWarning)
        return getpass.getpass(
            prompt, cast("TextIO | None", stream), echo_char=echo_char
        )


@final
class Getpass(Object, name="Getpass"):
    """Python's `getpass`, as a class: `Getpass.getpass("Password: ")`.

    Every name in Python 3.15's `getpass.__all__`.
    `tests/test_types/test_getpass.py` holds the class to it, so a name a later
    Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    GetPassWarning = GetPassWarning

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Getpass has no instances — send its functions to the class, "
            "as in Getpass.getuser()"
        )

    @staticmethod
    def getpass(
        prompt: Str | str = "Password: ",
        stream: File | NoneClass | None = None,
        *,
        echo_char: Str | str | NoneClass | None = None,
    ) -> Str:
        try:
            return Str(
                answer(_read, _prompt(prompt), _stream(stream), _echo_char(echo_char))
            )
        except EOFError as exc:
            reraise_programs_own(exc)
            raise mirrors.EOFError("there is no more input to read") from None

    @staticmethod
    def getuser() -> Str:
        return Str(answer(getpass.getuser))
