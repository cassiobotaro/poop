"""`Base64`, the injected class that mirrors Python's `base64` module.

Built as `Math` and `Re` are
(`doc/adr/0110-base64-is-an-injected-class-mirroring-the-base64-module.md`):
its two constants are attributes and its functions are messages of the class,
under `base64`'s names and with `base64`'s parameters. Data goes in as a
`bytes`, a `bytearray` or a `memoryview` (a decoder also takes an ASCII `str`,
as Python's does) and comes out as a `bytes`. `encode` and `decode` read one `File` opened as bytes
and write another, as Python's read and write file objects.
"""

import base64
import binascii
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent
from poop.types.boolean import Boolean
from poop.types.bytes import Bytes
from poop.types.exceptions import PoopExcMeta, module_mirror
from poop.types.file import File
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.byte_array import ByteArray
    from poop.types.memory_view import MemoryView
    from poop.types.none import NoneClass
    from poop.types.string import Str

    type Data = Bytes | ByteArray | MemoryView
    type Text = Data | Str | bytes
    type Flag = Boolean | bool


# `binascii.Error`, what a malformed encoding raises. `base64` documents it
# and does not export it, so no attribute reaches it: a program catches it as
# the `ValueError` it is, as a Python program that does not import `binascii`
# does.
Error = module_mirror(binascii.Error, "ValueError")

_NATIVE_ERRORS: tuple[tuple[type[Exception], type[Exception]], ...] = (
    (binascii.Error, Error),
    (OverflowError, mirrors.OverflowError),
    (TypeError, mirrors.TypeError),
    (ValueError, mirrors.ValueError),
)

_BYTES_LIKE = (bytes, bytearray, memoryview)


def _answer(fn: Callable[..., bytes], *args: object, **kwargs: object) -> Bytes:
    """`fn`'s bytes as a POOP `bytes`, with a refusal of `base64`'s as its mirror.

    `base64`'s sentences name no construct POOP forbids (`Incorrect padding`,
    `Non-base64 digit found`, `invalid altchars: b'abc'`), so they pass
    through unchanged (ADR 38). Keywords holding `MISSING` are left out, so
    `fn` decides what an absent one means, as `b64decode`'s `validate` needs.
    """
    given = {k: v for k, v in kwargs.items() if v is not MISSING}
    try:
        return Bytes(fn(*args, **given))
    except Exception as exc:
        if isinstance(type(exc), PoopExcMeta):
            raise
        for native, mirror in _NATIVE_ERRORS:
            if isinstance(exc, native):
                raise mirror(str(exc)) from None
        raise


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _binary(value: object, selector: str, role: str) -> object:
    """The native file under a `File` opened as bytes, as `encode` reads one."""
    if isinstance(value, File) and value._binary:
        return value._file
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a file opened as bytes, got {_kind(value)}"
    )


def _transcode(
    fn: Callable[[Any, Any], None], source: object, target: object, selector: str
) -> NoneClass:
    """`fn` from `source` to `target`, with `base64`'s refusal as its mirror."""
    # circular: path_ imports file, which this module imports
    from poop.types.path_ import _mirrored  # noqa: PLC0415

    native_in = _binary(source, selector, "input")
    native_out = _binary(target, selector, "output")
    try:
        fn(native_in, native_out)
    except binascii.Error as exc:
        reraise_programs_own(exc)
        raise Error(str(exc)) from None
    except OSError as exc:
        reraise_programs_own(exc)
        raise _mirrored(exc) from None
    return none


def _data(value: object, selector: str, role: str) -> bytes | bytearray | memoryview:
    raw = _faithful(value)
    if isinstance(raw, _BYTES_LIKE):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bytes-like object, got {_kind(value)}"
    )


def _encoded(
    value: object, selector: str, role: str
) -> str | bytes | bytearray | memoryview:
    # What a decoder reads: Python's also takes an ASCII `str`.
    raw = _faithful(value)
    if isinstance(raw, (str, *_BYTES_LIKE)):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or a bytes-like object, got {_kind(value)}"
    )


def _optional(
    value: object, selector: str, role: str, read: Callable[[object, str, str], object]
) -> object:
    return None if _is_absent(value) else read(value, selector, role)


def _given(
    value: object, selector: str, role: str, read: Callable[[object, str, str], object]
) -> object:
    return MISSING if value is MISSING else read(value, selector, role)


def _flag(value: object, selector: str, role: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, Boolean):
        return bool(value)
    raise mirrors.TypeError(f"#{selector}'s {role} must be a bool, got {_kind(value)}")


def _wrapcol(value: object, selector: str) -> int:
    return an_int(value, selector, "wrapcol")


@final
class Base64(Object, name="Base64"):
    """Python's `base64`, as a class: `Base64.b64encode(b"hi")`.

    Every function of Python 3.15's `base64.__all__`, `encode` and `decode`
    over `File`s opened as bytes, and its two constants, `MAXLINESIZE` and
    `MAXBINSIZE`. `tests/test_types/test_base64.py` holds the class to
    `dir(base64)`, so a function a later Python adds fails the suite instead
    of going unmirrored.
    """

    __slots__ = ()

    # Undocumented in typeshed, present in every Python 3.
    MAXLINESIZE = Int(base64.MAXLINESIZE)  # ty: ignore[missing-attribute]
    MAXBINSIZE = Int(base64.MAXBINSIZE)  # ty: ignore[missing-attribute]

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Base64 has no instances — send its functions to the class, "
            'as in Base64.b64encode(b"hi")'
        )

    @staticmethod
    def b64encode(
        s: Data,
        altchars: Data | NoneClass | None = None,
        *,
        padded: Flag = True,
        wrapcol: Int | int = 0,
    ) -> Bytes:
        return _answer(
            base64.b64encode,
            _data(s, "b64encode", "s"),
            altchars=_optional(altchars, "b64encode", "altchars", _data),
            padded=_flag(padded, "b64encode", "padded"),
            wrapcol=_wrapcol(wrapcol, "b64encode"),
        )

    @staticmethod
    def b64decode(  # noqa: PLR0913 — base64.b64decode's own parameters
        s: Text,
        altchars: Text | NoneClass | None = None,
        validate: Flag | MISSING = MISSING,
        *,
        padded: Flag = True,
        ignorechars: Text | MISSING = MISSING,
        canonical: Flag = False,
    ) -> Bytes:
        # `validate`'s default hangs on whether `ignorechars` was given, so an
        # absent one is left to `base64` to read.
        return _answer(
            base64.b64decode,
            _encoded(s, "b64decode", "s"),
            altchars=_optional(altchars, "b64decode", "altchars", _encoded),
            validate=_given(validate, "b64decode", "validate", _flag),
            padded=_flag(padded, "b64decode", "padded"),
            ignorechars=_given(ignorechars, "b64decode", "ignorechars", _encoded),
            canonical=_flag(canonical, "b64decode", "canonical"),
        )

    @staticmethod
    def standard_b64encode(s: Data) -> Bytes:
        return _answer(base64.standard_b64encode, _data(s, "standard_b64encode", "s"))

    @staticmethod
    def standard_b64decode(s: Text) -> Bytes:
        return _answer(
            base64.standard_b64decode, _encoded(s, "standard_b64decode", "s")
        )

    @staticmethod
    def urlsafe_b64encode(s: Data, *, padded: Flag = True) -> Bytes:
        return _answer(
            base64.urlsafe_b64encode,
            _data(s, "urlsafe_b64encode", "s"),
            padded=_flag(padded, "urlsafe_b64encode", "padded"),
        )

    @staticmethod
    def urlsafe_b64decode(s: Text, *, padded: Flag = False) -> Bytes:
        return _answer(
            base64.urlsafe_b64decode,
            _encoded(s, "urlsafe_b64decode", "s"),
            padded=_flag(padded, "urlsafe_b64decode", "padded"),
        )

    @staticmethod
    def b32encode(s: Data, *, padded: Flag = True, wrapcol: Int | int = 0) -> Bytes:
        return _answer(
            base64.b32encode,
            _data(s, "b32encode", "s"),
            padded=_flag(padded, "b32encode", "padded"),
            wrapcol=_wrapcol(wrapcol, "b32encode"),
        )

    @staticmethod
    def b32decode(  # noqa: PLR0913 — base64.b32decode's own parameters
        s: Text,
        casefold: Flag = False,
        map01: Text | NoneClass | None = None,
        *,
        padded: Flag = True,
        ignorechars: Text = b"",
        canonical: Flag = False,
    ) -> Bytes:
        return _answer(
            base64.b32decode,
            _encoded(s, "b32decode", "s"),
            casefold=_flag(casefold, "b32decode", "casefold"),
            map01=_optional(map01, "b32decode", "map01", _encoded),
            padded=_flag(padded, "b32decode", "padded"),
            ignorechars=_encoded(ignorechars, "b32decode", "ignorechars"),
            canonical=_flag(canonical, "b32decode", "canonical"),
        )

    @staticmethod
    def b32hexencode(s: Data, *, padded: Flag = True, wrapcol: Int | int = 0) -> Bytes:
        return _answer(
            base64.b32hexencode,
            _data(s, "b32hexencode", "s"),
            padded=_flag(padded, "b32hexencode", "padded"),
            wrapcol=_wrapcol(wrapcol, "b32hexencode"),
        )

    @staticmethod
    def b32hexdecode(
        s: Text,
        casefold: Flag = False,
        *,
        padded: Flag = True,
        ignorechars: Text = b"",
        canonical: Flag = False,
    ) -> Bytes:
        return _answer(
            base64.b32hexdecode,
            _encoded(s, "b32hexdecode", "s"),
            casefold=_flag(casefold, "b32hexdecode", "casefold"),
            padded=_flag(padded, "b32hexdecode", "padded"),
            ignorechars=_encoded(ignorechars, "b32hexdecode", "ignorechars"),
            canonical=_flag(canonical, "b32hexdecode", "canonical"),
        )

    @staticmethod
    def b16encode(s: Data, *, wrapcol: Int | int = 0) -> Bytes:
        return _answer(
            base64.b16encode,
            _data(s, "b16encode", "s"),
            wrapcol=_wrapcol(wrapcol, "b16encode"),
        )

    @staticmethod
    def b16decode(s: Text, casefold: Flag = False, *, ignorechars: Text = b"") -> Bytes:
        return _answer(
            base64.b16decode,
            _encoded(s, "b16decode", "s"),
            casefold=_flag(casefold, "b16decode", "casefold"),
            ignorechars=_encoded(ignorechars, "b16decode", "ignorechars"),
        )

    @staticmethod
    def b85encode(b: Data, pad: Flag = False, *, wrapcol: Int | int = 0) -> Bytes:
        return _answer(
            base64.b85encode,
            _data(b, "b85encode", "b"),
            pad=_flag(pad, "b85encode", "pad"),
            wrapcol=_wrapcol(wrapcol, "b85encode"),
        )

    @staticmethod
    def b85decode(
        b: Text, *, ignorechars: Text = b"", canonical: Flag = False
    ) -> Bytes:
        return _answer(
            base64.b85decode,
            _encoded(b, "b85decode", "b"),
            ignorechars=_encoded(ignorechars, "b85decode", "ignorechars"),
            canonical=_flag(canonical, "b85decode", "canonical"),
        )

    @staticmethod
    def a85encode(
        b: Data,
        *,
        foldspaces: Flag = False,
        wrapcol: Int | int = 0,
        pad: Flag = False,
        adobe: Flag = False,
    ) -> Bytes:
        return _answer(
            base64.a85encode,
            _data(b, "a85encode", "b"),
            foldspaces=_flag(foldspaces, "a85encode", "foldspaces"),
            wrapcol=_wrapcol(wrapcol, "a85encode"),
            pad=_flag(pad, "a85encode", "pad"),
            adobe=_flag(adobe, "a85encode", "adobe"),
        )

    @staticmethod
    def a85decode(
        b: Text,
        *,
        foldspaces: Flag = False,
        adobe: Flag = False,
        ignorechars: Text = b" \t\n\r\x0b",
        canonical: Flag = False,
    ) -> Bytes:
        return _answer(
            base64.a85decode,
            _encoded(b, "a85decode", "b"),
            foldspaces=_flag(foldspaces, "a85decode", "foldspaces"),
            adobe=_flag(adobe, "a85decode", "adobe"),
            ignorechars=_encoded(ignorechars, "a85decode", "ignorechars"),
            canonical=_flag(canonical, "a85decode", "canonical"),
        )

    @staticmethod
    def z85encode(s: Data, pad: Flag = False, *, wrapcol: Int | int = 0) -> Bytes:
        return _answer(
            base64.z85encode,
            _data(s, "z85encode", "s"),
            pad=_flag(pad, "z85encode", "pad"),
            wrapcol=_wrapcol(wrapcol, "z85encode"),
        )

    @staticmethod
    def z85decode(
        s: Text, *, ignorechars: Text = b"", canonical: Flag = False
    ) -> Bytes:
        return _answer(
            base64.z85decode,
            _encoded(s, "z85decode", "s"),
            ignorechars=_encoded(ignorechars, "z85decode", "ignorechars"),
            canonical=_flag(canonical, "z85decode", "canonical"),
        )

    @staticmethod
    def encodebytes(s: Data) -> Bytes:
        return _answer(base64.encodebytes, _data(s, "encodebytes", "s"))

    @staticmethod
    def decodebytes(s: Data) -> Bytes:
        return _answer(base64.decodebytes, _data(s, "decodebytes", "s"))

    @staticmethod
    def encode(input: File, output: File) -> NoneClass:  # noqa: A002 — base64's own name
        return _transcode(base64.encode, input, output, "encode")

    @staticmethod
    def decode(input: File, output: File) -> NoneClass:  # noqa: A002 — base64's own name
        return _transcode(base64.decode, input, output, "decode")
