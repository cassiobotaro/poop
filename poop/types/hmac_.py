"""`Hmac`, the injected class that mirrors Python's `hmac` module.

Built as `Hashlib` is
(`doc/adr/0177-hmac-is-an-injected-class-mirroring-the-hmac-module.md`): its
functions are messages of the class and its constants attributes, under
`hmac`'s names and with `hmac`'s parameters. `HMAC` is a POOP class a program
builds, as in Python, and answers the methods of Python's. The digest is named
by a `str` or by one of `Hashlib`'s constructors, never by a block of the
program's, since what a block answers is a POOP hash and `hmac` feeds its
inner and outer hashes Python's bytes.
"""

import hmac
from typing import TYPE_CHECKING, Never, Self, final

from poop.types import mirrors
from poop.types._hooked import begun, copied, crossing, past
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.block import Block
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.hashlib_ import Hashlib, _answer, _data, _kind, blake2b, blake2s
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str

if TYPE_CHECKING:
    from poop.types.boolean import Boolean
    from poop.types.byte_array import ByteArray
    from poop.types.memory_view import MemoryView
    from poop.types.none import NoneClass

    type Key = Bytes | ByteArray
    type Data = Bytes | ByteArray | MemoryView
    type Digestmod = Str | Block[..., object] | type[blake2b | blake2s]


# What `Hashlib.sha256` answers a program is a fresh block over the function
# the class holds, so that function is the key; BLAKE2's are the classes.
_CONSTRUCTORS: dict[object, str] = {
    **{
        vars(Hashlib)[name].__func__: name
        for name in (
            "md5",
            "sha1",
            "sha224",
            "sha256",
            "sha384",
            "sha512",
            "sha3_224",
            "sha3_256",
            "sha3_384",
            "sha3_512",
            "shake_128",
            "shake_256",
        )
    },
    blake2b: "blake2b",
    blake2s: "blake2s",
}

_EXAMPLE = 'as in Hmac.new(b"key", b"msg", "sha256")'


def _key(value: object, selector: str) -> bytes | bytearray:
    # `hmac` takes a key of `bytes` or `bytearray` alone, a `memoryview` not.
    raw = _faithful(value)
    if isinstance(raw, (bytes, bytearray)):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s key must be a bytes or a bytearray, got {_kind(value)}"
    )


def _message(
    value: object, selector: str, role: str
) -> bytes | bytearray | memoryview | None:
    if _is_absent(value):
        return None
    return _data(value, selector, role)


def _digestmod(value: object, selector: str, role: str) -> str:
    """The name of the digest `value` stands for, as `hashlib.new` spells it."""
    if _is_absent(value):
        raise mirrors.TypeError(f"#{selector}'s {role} is required — {_EXAMPLE}")
    if isinstance(value, Str):
        return value._value
    target = value._fn if isinstance(value, Block) else value
    name = _CONSTRUCTORS.get(target)
    if name is not None:
        return name
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or one of Hashlib's constructors, "
        f"got {_kind(value)}"
    )


# Making one with a message updates it.
_HOOKS = {"update": crossing("update")}


@final
class HMAC(Object, name="HMAC"):
    """Python's `hmac.HMAC`: `Hmac.HMAC(b"key", b"msg", "sha256")`.

    Its data attributes are read-only attributes, as `Hashlib`'s hashes' are:
    `h.name`, `h.digest_size`, `h.block_size` and the legacy `h.blocksize`.
    """

    __slots__ = ("_native",)

    _native: hmac.HMAC

    def __init__(
        self,
        key: Key,
        msg: Data | NoneClass | None = None,
        digestmod: Digestmod | NoneClass | None = None,
    ) -> None:
        _answer(
            begun(self, hmac.HMAC, _HOOKS),
            _key(key, "HMAC"),
            _message(msg, "HMAC", "msg"),
            _digestmod(digestmod, "HMAC", "digestmod"),
        )

    @classmethod
    def _of(cls, native: hmac.HMAC) -> Self:
        made = object.__new__(cls)
        made._native = native
        return made

    @property
    def name(self) -> Str:
        return Str(self._native.name)

    @property
    def digest_size(self) -> Int:
        return Int(self._native.digest_size)

    @property
    def block_size(self) -> Int:
        return Int(self._native.block_size)

    @property
    def blocksize(self) -> Int:
        return Int(self._native.blocksize)  # ty: ignore[missing-attribute] — a legacy class attribute the stubs omit

    def update(self, msg: Data) -> NoneClass:
        past(self._native).update(_data(msg, "update", "msg"))
        return none

    def copy(self) -> Self:
        return copied(self, self._native.copy(), hmac.HMAC, _HOOKS)

    def digest(self) -> Bytes:
        return Bytes(self._native.digest())

    def hexdigest(self) -> Str:
        return Str(self._native.hexdigest())


@final
class Hmac(Object, name="Hmac"):
    """Python's `hmac`, as a class: `Hmac.new(b"key", b"msg", "sha256")`.

    Every public name of Python 3.15's `hmac`, which has no `__all__`.
    `trans_36` and `trans_5C` are `bytes`, and `digest_size` is `none`, as
    Python's are. `tests/test_types/test_hmac.py` holds the class to the
    module's names.
    """

    __slots__ = ()

    HMAC = HMAC

    digest_size = none
    trans_36 = Bytes(hmac.trans_36)
    trans_5C = Bytes(hmac.trans_5C)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            f"Hmac has no instances — send its functions to the class, {_EXAMPLE}"
        )

    @staticmethod
    def new(
        key: Key,
        msg: Data | NoneClass | None = None,
        digestmod: Digestmod | NoneClass | None = None,
    ) -> HMAC:
        return HMAC._of(
            _answer(
                hmac.new,
                _key(key, "new"),
                _message(msg, "new", "msg"),
                _digestmod(digestmod, "new", "digestmod"),
            )
        )

    @staticmethod
    def digest(key: Key, msg: Data, digest: Digestmod) -> Bytes:
        return Bytes(
            _answer(
                hmac.digest,
                _key(key, "digest"),
                _data(msg, "digest", "msg"),
                _digestmod(digest, "digest", "digest"),
            )
        )

    @staticmethod
    def compare_digest(a: Str | Data, b: Str | Data) -> Boolean:
        # Two `str`s of ASCII, or two bytes-like objects; any other pair is
        # refused in `hmac`'s sentence.
        return to_boolean(_answer(hmac.compare_digest, _faithful(a), _faithful(b)))
