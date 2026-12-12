"""`Binascii`, the injected class that mirrors Python's `binascii` module.

Built as `Base64` is
(`doc/adr/0212-binascii-is-an-injected-class-mirroring-the-binascii-module.md`),
and on its guards: the alphabets are attributes and the functions are
messages of the class, under `binascii`'s names and with `binascii`'s
parameters. Data goes in as a `bytes`, a `bytearray` or a `memoryview` (a
decoder also takes an ASCII `str`, as Python's does), and comes out as a
`bytes`, or an `int` for a checksum.
"""

import binascii
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.base64_ import Error, _data, _encoded, _flag
from poop.types.base64_ import _answer as _bytes_answer
from poop.types.bytes import Bytes
from poop.types.exceptions import module_mirror
from poop.types.int import Int
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.byte_array import ByteArray
    from poop.types.memory_view import MemoryView
    from poop.types.none import NoneClass
    from poop.types.string import Str

    type Data = Bytes | ByteArray | MemoryView | bytes
    type Text = Data | Str | bytes
    type Flag = Boolean | bool


# `binascii.Incomplete` derives from `Exception` alone. Nothing in Python 3.15
# raises it any longer; it is mirrored so a handler written for it can name it.
Incomplete = module_mirror(binascii.Incomplete, "Exception")


def _int(value: object, selector: str, role: str) -> int:
    return an_int(value, selector, role)


def _separator(value: object, selector: str) -> str | bytes | bytearray | None:
    if _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, (str, bytes, bytearray)):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s sep must be a str or a bytes-like object, "
        f"got {article(type(value).__name__)}"
    )


def _hex(
    fn: Callable[..., bytes], selector: str, data: object, sep: object, per: object
) -> Bytes:
    args: list[object] = [_data(data, selector, "data")]
    separator = _separator(sep, selector)
    if separator is not None:
        args += [separator, _int(per, selector, "bytes_per_sep")]
    return _bytes_answer(fn, *args)


def _checksum(fn: Callable[..., int], *args: object) -> Int:
    try:
        return Int(fn(*args))
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None


@final
class Binascii(Object, name="Binascii"):
    """Python's `binascii`, as a class: `Binascii.hexlify(b"hi")`.

    Every public name of Python 3.15's `binascii`.
    `tests/test_types/test_binascii.py` holds the class to `dir(binascii)`,
    so a name a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    ASCII85_ALPHABET = Bytes(binascii.ASCII85_ALPHABET)
    BASE32HEX_ALPHABET = Bytes(binascii.BASE32HEX_ALPHABET)
    BASE32_ALPHABET = Bytes(binascii.BASE32_ALPHABET)
    BASE64_ALPHABET = Bytes(binascii.BASE64_ALPHABET)
    BASE85_ALPHABET = Bytes(binascii.BASE85_ALPHABET)
    BINHEX_ALPHABET = Bytes(binascii.BINHEX_ALPHABET)
    CRYPT_ALPHABET = Bytes(binascii.CRYPT_ALPHABET)
    URLSAFE_BASE64_ALPHABET = Bytes(binascii.URLSAFE_BASE64_ALPHABET)
    UU_ALPHABET = Bytes(binascii.UU_ALPHABET)
    Z85_ALPHABET = Bytes(binascii.Z85_ALPHABET)

    Error = Error
    Incomplete = Incomplete

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Binascii has no instances — send its functions to the class, "
            'as in Binascii.hexlify(b"hi")'
        )

    # Hexadecimal.

    @staticmethod
    def b2a_hex(
        data: Data, sep: Text | NoneClass | None = None, bytes_per_sep: Int | int = 1
    ) -> Bytes:
        return _hex(binascii.b2a_hex, "b2a_hex", data, sep, bytes_per_sep)

    @staticmethod
    def hexlify(
        data: Data, sep: Text | NoneClass | None = None, bytes_per_sep: Int | int = 1
    ) -> Bytes:
        return _hex(binascii.hexlify, "hexlify", data, sep, bytes_per_sep)

    @staticmethod
    def a2b_hex(hexstr: Text, /, *, ignorechars: Text = b"") -> Bytes:
        return _bytes_answer(
            binascii.a2b_hex,
            _encoded(hexstr, "a2b_hex", "hexstr"),
            ignorechars=_encoded(ignorechars, "a2b_hex", "ignorechars"),
        )

    @staticmethod
    def unhexlify(hexstr: Text, /, *, ignorechars: Text = b"") -> Bytes:
        return _bytes_answer(
            binascii.unhexlify,
            _encoded(hexstr, "unhexlify", "hexstr"),
            ignorechars=_encoded(ignorechars, "unhexlify", "ignorechars"),
        )

    # Base 64.

    @staticmethod
    def b2a_base64(
        data: Data,
        /,
        *,
        padded: Flag = True,
        wrapcol: Int | int = 0,
        newline: Flag = True,
        alphabet: Data = binascii.BASE64_ALPHABET,
    ) -> Bytes:
        return _bytes_answer(
            binascii.b2a_base64,
            _data(data, "b2a_base64", "data"),
            padded=_flag(padded, "b2a_base64", "padded"),
            wrapcol=_int(wrapcol, "b2a_base64", "wrapcol"),
            newline=_flag(newline, "b2a_base64", "newline"),
            alphabet=_data(alphabet, "b2a_base64", "alphabet"),
        )

    @staticmethod
    def a2b_base64(  # noqa: PLR0913 — binascii's own parameters
        data: Text,
        /,
        *,
        strict_mode: Flag = False,
        padded: Flag = True,
        alphabet: Data = binascii.BASE64_ALPHABET,
        ignorechars: Text = b"",
        canonical: Flag = False,
    ) -> Bytes:
        return _bytes_answer(
            binascii.a2b_base64,
            _encoded(data, "a2b_base64", "data"),
            strict_mode=_flag(strict_mode, "a2b_base64", "strict_mode"),
            padded=_flag(padded, "a2b_base64", "padded"),
            alphabet=_data(alphabet, "a2b_base64", "alphabet"),
            ignorechars=_encoded(ignorechars, "a2b_base64", "ignorechars"),
            canonical=_flag(canonical, "a2b_base64", "canonical"),
        )

    # Base 32.

    @staticmethod
    def b2a_base32(
        data: Data,
        /,
        *,
        padded: Flag = True,
        wrapcol: Int | int = 0,
        alphabet: Data = binascii.BASE32_ALPHABET,
    ) -> Bytes:
        return _bytes_answer(
            binascii.b2a_base32,
            _data(data, "b2a_base32", "data"),
            padded=_flag(padded, "b2a_base32", "padded"),
            wrapcol=_int(wrapcol, "b2a_base32", "wrapcol"),
            alphabet=_data(alphabet, "b2a_base32", "alphabet"),
        )

    @staticmethod
    def a2b_base32(
        data: Text,
        /,
        *,
        padded: Flag = True,
        alphabet: Data = binascii.BASE32_ALPHABET,
        ignorechars: Text = b"",
        canonical: Flag = False,
    ) -> Bytes:
        return _bytes_answer(
            binascii.a2b_base32,
            _encoded(data, "a2b_base32", "data"),
            padded=_flag(padded, "a2b_base32", "padded"),
            alphabet=_data(alphabet, "a2b_base32", "alphabet"),
            ignorechars=_encoded(ignorechars, "a2b_base32", "ignorechars"),
            canonical=_flag(canonical, "a2b_base32", "canonical"),
        )

    # Base 85 and Ascii85.

    @staticmethod
    def b2a_base85(
        data: Data,
        /,
        *,
        pad: Flag = False,
        wrapcol: Int | int = 0,
        alphabet: Data = binascii.BASE85_ALPHABET,
    ) -> Bytes:
        return _bytes_answer(
            binascii.b2a_base85,
            _data(data, "b2a_base85", "data"),
            pad=_flag(pad, "b2a_base85", "pad"),
            wrapcol=_int(wrapcol, "b2a_base85", "wrapcol"),
            alphabet=_data(alphabet, "b2a_base85", "alphabet"),
        )

    @staticmethod
    def a2b_base85(
        data: Text,
        /,
        *,
        alphabet: Data = binascii.BASE85_ALPHABET,
        ignorechars: Text = b"",
        canonical: Flag = False,
    ) -> Bytes:
        return _bytes_answer(
            binascii.a2b_base85,
            _encoded(data, "a2b_base85", "data"),
            alphabet=_data(alphabet, "a2b_base85", "alphabet"),
            ignorechars=_encoded(ignorechars, "a2b_base85", "ignorechars"),
            canonical=_flag(canonical, "a2b_base85", "canonical"),
        )

    @staticmethod
    def b2a_ascii85(
        data: Data,
        /,
        *,
        foldspaces: Flag = False,
        wrapcol: Int | int = 0,
        pad: Flag = False,
        adobe: Flag = False,
    ) -> Bytes:
        return _bytes_answer(
            binascii.b2a_ascii85,
            _data(data, "b2a_ascii85", "data"),
            foldspaces=_flag(foldspaces, "b2a_ascii85", "foldspaces"),
            wrapcol=_int(wrapcol, "b2a_ascii85", "wrapcol"),
            pad=_flag(pad, "b2a_ascii85", "pad"),
            adobe=_flag(adobe, "b2a_ascii85", "adobe"),
        )

    @staticmethod
    def a2b_ascii85(
        data: Text,
        /,
        *,
        foldspaces: Flag = False,
        adobe: Flag = False,
        ignorechars: Text = b"",
        canonical: Flag = False,
    ) -> Bytes:
        return _bytes_answer(
            binascii.a2b_ascii85,
            _encoded(data, "a2b_ascii85", "data"),
            foldspaces=_flag(foldspaces, "a2b_ascii85", "foldspaces"),
            adobe=_flag(adobe, "a2b_ascii85", "adobe"),
            ignorechars=_encoded(ignorechars, "a2b_ascii85", "ignorechars"),
            canonical=_flag(canonical, "a2b_ascii85", "canonical"),
        )

    # Uuencode and quoted-printable.

    @staticmethod
    def b2a_uu(data: Data, /, *, backtick: Flag = False) -> Bytes:
        return _bytes_answer(
            binascii.b2a_uu,
            _data(data, "b2a_uu", "data"),
            backtick=_flag(backtick, "b2a_uu", "backtick"),
        )

    @staticmethod
    def a2b_uu(data: Text, /) -> Bytes:
        return _bytes_answer(binascii.a2b_uu, _encoded(data, "a2b_uu", "data"))

    @staticmethod
    def b2a_qp(
        data: Data,
        quotetabs: Flag = False,
        istext: Flag = True,
        header: Flag = False,
    ) -> Bytes:
        return _bytes_answer(
            binascii.b2a_qp,
            _data(data, "b2a_qp", "data"),
            quotetabs=_flag(quotetabs, "b2a_qp", "quotetabs"),
            istext=_flag(istext, "b2a_qp", "istext"),
            header=_flag(header, "b2a_qp", "header"),
        )

    @staticmethod
    def a2b_qp(data: Text, header: Flag = False) -> Bytes:
        return _bytes_answer(
            binascii.a2b_qp,
            _encoded(data, "a2b_qp", "data"),
            header=_flag(header, "a2b_qp", "header"),
        )

    # Checksums.

    @staticmethod
    def crc32(data: Data, crc: Int | int = 0, /) -> Int:
        return _checksum(
            binascii.crc32, _data(data, "crc32", "data"), _int(crc, "crc32", "crc")
        )

    @staticmethod
    def crc_hqx(data: Data, crc: Int | int, /) -> Int:
        return _checksum(
            binascii.crc_hqx,
            _data(data, "crc_hqx", "data"),
            _int(crc, "crc_hqx", "crc"),
        )
