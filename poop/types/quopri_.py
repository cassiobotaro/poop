"""`Quopri`, the injected class that mirrors Python's `quopri` module.

Built as `Base64` is
(`doc/adr/0161-quopri-is-an-injected-class-mirroring-the-quopri-module.md`),
and on its guards: the four functions are messages of the class, under
`quopri`'s names and with `quopri`'s parameters. `encodestring` and
`decodestring` take and answer `bytes`; `encode` and `decode` read a `File`
opened as bytes and write another.
"""

import quopri
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._filelike import filelike
from poop.types._message import article
from poop.types._raw import _faithful
from poop.types.base64_ import _answer, _data, _flag
from poop.types.file import File
from poop.types.file import _answer as on_file
from poop.types.none import none
from poop.types.object import Object

if TYPE_CHECKING:
    import io

    from poop.types.boolean import Boolean
    from poop.types.byte_array import ByteArray
    from poop.types.bytes import Bytes
    from poop.types.memory_view import MemoryView
    from poop.types.none import NoneClass

    type Data = Bytes | ByteArray | MemoryView | bytes
    type Flag = Boolean | bool


def _encoded(value: object) -> object:
    """What `decodestring` reads, which may be ASCII text."""
    raw = _faithful(value)
    return raw if isinstance(raw, str) else _data(value, "decodestring", "s")


def _binary(value: object, selector: str, role: str) -> io.IOBase:
    if isinstance(value, File) and value._binary:
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a file opened as bytes, "
        f"got {article(type(value).__name__)}"
    )


@final
class Quopri(Object, name="Quopri"):
    """Python's `quopri`, as a class: `Quopri.encodestring(b"a=b")`.

    Every name in Python 3.15's `quopri.__all__`.
    `tests/test_types/test_quopri.py` holds the class to it, so a name a later
    Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Quopri has no instances — send its functions to the class, "
            'as in Quopri.encodestring(b"a=b")'
        )

    @staticmethod
    def encodestring(s: Data, quotetabs: Flag = False, header: Flag = False) -> Bytes:
        return _answer(
            quopri.encodestring,
            _data(s, "encodestring", "s"),
            _flag(quotetabs, "encodestring", "quotetabs"),
            _flag(header, "encodestring", "header"),
        )

    @staticmethod
    def decodestring(s: Data, header: Flag = False) -> Bytes:
        return _answer(
            quopri.decodestring,
            _encoded(s),
            _flag(header, "decodestring", "header"),
        )

    @staticmethod
    def encode(
        input: File,  # noqa: A002 — quopri's own name
        output: File,
        quotetabs: Flag,
        header: Flag = False,
    ) -> NoneClass:
        on_file(
            quopri.encode,
            _binary(input, "encode", "input"),
            _binary(output, "encode", "output"),
            _flag(quotetabs, "encode", "quotetabs"),
            _flag(header, "encode", "header"),
        )
        return none

    @staticmethod
    def decode(
        input: File,  # noqa: A002 — quopri's own name
        output: File,
        header: Flag = False,
    ) -> NoneClass:
        on_file(
            quopri.decode,
            _binary(input, "decode", "input"),
            _binary(output, "decode", "output"),
            _flag(header, "decode", "header"),
        )
        return none
