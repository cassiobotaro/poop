"""`Hashlib`, the injected class that mirrors Python's `hashlib` module.

Built as `Re` is
(`doc/adr/0109-hashlib-is-an-injected-class-mirroring-the-hashlib-module.md`):
its two sets of algorithm names are attributes and its functions are messages
of the class, under `hashlib`'s names and with `hashlib`'s parameters. What a
constructor answers is POOP's: a `HASH`, a `HASHXOF`, a `blake2b` or a
`blake2s`, each answering the methods of the Python object of that name. Data
goes in as a `bytes`, a `bytearray` or a `memoryview`, and a digest comes out
as a `bytes`. `file_digest` reads a `File` opened as bytes.
"""

import hashlib
from typing import TYPE_CHECKING, Any, Never, Self, cast, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._filelike import filelike
from poop.types._message import article
from poop.types._raw import BUFFERS, Buffer, _faithful
from poop.types._unwrap import _is_absent, as_flag
from poop.types.bytes import Bytes
from poop.types.exceptions import PoopExcMeta
from poop.types.frozen_set import FrozenSet
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
lazy from poop.types.boolean import Boolean

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.block import Block
    from poop.types.byte_array import ByteArray
    from poop.types.file import File
    from poop.types.memory_view import MemoryView
    from poop.types.none import NoneClass

    type Data = Bytes | ByteArray | MemoryView | bytes
    type Flag = Boolean | bool
    type Count = Int | int
    type Digest = Str | Block[..., object] | type[blake2b | blake2s]


_NATIVE_ERRORS: tuple[tuple[type[Exception], type[Exception]], ...] = (
    (OverflowError, mirrors.OverflowError),
    (TypeError, mirrors.TypeError),
    (ValueError, mirrors.ValueError),
)


def _answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with a refusal of `hashlib`'s raised as its mirror.

    `hashlib`'s sentences name no construct POOP forbids (`unsupported hash
    type nope`, `length cannot be negative`, `n must be a power of 2`), so
    they pass through unchanged (ADR 38).
    """
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        if isinstance(type(exc), PoopExcMeta):
            raise
        for native, mirror in _NATIVE_ERRORS:
            if isinstance(exc, native):
                raise mirror(str(exc)) from None
        raise


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _data(value: object, selector: str, role: str) -> Buffer:
    raw = _faithful(value)
    if isinstance(raw, BUFFERS):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bytes-like object, got {_kind(value)}"
    )


def _name(value: object, selector: str, role: str) -> str:
    if isinstance(value, Str):
        return value._value
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


def _flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(f"#{selector}'s {role} must be a bool, got {_kind(value)}")


class _Hash(Object, name="object"):
    """What every hash object answers: Python's `HASH` protocol.

    Its data attributes are read-only attributes, as Python's are: `h.name`,
    `h.digest_size`, `h.block_size`. The rest are messages.
    """

    __slots__ = ("_native",)

    # `_hashlib.HASH`, `_hashlib.HASHXOF`, `blake2b` or `blake2s`: classes
    # with one protocol and no common base to name it by.
    _native: Any

    @classmethod
    def _of(cls, native: object) -> Self:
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

    def update(self, data: Data) -> NoneClass:
        self._native.update(_data(data, "update", "data"))
        return none

    def copy(self) -> Self:
        return self._of(self._native.copy())

    def __str__(self) -> str:
        return repr(self._native)


class _FixedHash(_Hash, name="object"):
    """A hash whose digest has a fixed size: every one but the SHAKEs."""

    __slots__ = ()

    def digest(self) -> Bytes:
        return Bytes(self._native.digest())

    def hexdigest(self) -> Str:
        return Str(self._native.hexdigest())


@final
class HASH(_FixedHash, name="HASH"):
    """Python's `_hashlib.HASH`: what `Hashlib.sha256` and its siblings answer."""

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "HASH has no constructor — Hashlib.sha256 and its siblings answer one"
        )


@final
class HASHXOF(_Hash, name="HASHXOF"):
    """Python's `_hashlib.HASHXOF`: what `shake_128` and `shake_256` answer.

    A SHAKE digest is as long as the program asks for, so `digest` and
    `hexdigest` take the length.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "HASHXOF has no constructor — Hashlib.shake_128 and "
            "Hashlib.shake_256 answer one"
        )

    def digest(self, length: Count) -> Bytes:
        return Bytes(_answer(self._native.digest, an_int(length, "digest", "length")))

    def hexdigest(self, length: Count) -> Str:
        return Str(
            _answer(self._native.hexdigest, an_int(length, "hexdigest", "length"))
        )


class _Blake2(_FixedHash, name="object"):
    """`blake2b` and `blake2s`: classes a program builds, with their parameters."""

    __slots__ = ()

    _native_class: type[hashlib.blake2b | hashlib.blake2s]

    def __init__(  # noqa: PLR0913 — hashlib.blake2b's own parameters
        self,
        data: Data = b"",
        *,
        digest_size: Count | None = None,
        key: Data = b"",
        salt: Data = b"",
        person: Data = b"",
        fanout: Count = 1,
        depth: Count = 1,
        leaf_size: Count = 0,
        node_offset: Count = 0,
        node_depth: Count = 0,
        inner_size: Count = 0,
        last_node: Flag = False,
        usedforsecurity: Flag = True,
    ) -> None:
        selector = type(self).__name__
        native = self._native_class
        self._native = _answer(
            native,
            _data(data, selector, "data"),
            digest_size=native.MAX_DIGEST_SIZE
            if _is_absent(digest_size)
            else an_int(digest_size, selector, "digest_size"),
            key=_data(key, selector, "key"),
            salt=_data(salt, selector, "salt"),
            person=_data(person, selector, "person"),
            fanout=an_int(fanout, selector, "fanout"),
            depth=an_int(depth, selector, "depth"),
            leaf_size=an_int(leaf_size, selector, "leaf_size"),
            node_offset=an_int(node_offset, selector, "node_offset"),
            node_depth=an_int(node_depth, selector, "node_depth"),
            inner_size=an_int(inner_size, selector, "inner_size"),
            last_node=_flag(last_node, selector, "last_node"),
            usedforsecurity=_flag(usedforsecurity, selector, "usedforsecurity"),
        )


@final
class blake2b(_Blake2, name="blake2b"):  # noqa: N801 — hashlib's own name
    """Python's `hashlib.blake2b`, a class: `Hashlib.blake2b(b"x", digest_size=16)`."""

    __slots__ = ()

    _native_class = hashlib.blake2b

    SALT_SIZE = Int(hashlib.blake2b.SALT_SIZE)
    PERSON_SIZE = Int(hashlib.blake2b.PERSON_SIZE)
    MAX_KEY_SIZE = Int(hashlib.blake2b.MAX_KEY_SIZE)
    MAX_DIGEST_SIZE = Int(hashlib.blake2b.MAX_DIGEST_SIZE)


@final
class blake2s(_Blake2, name="blake2s"):  # noqa: N801 — hashlib's own name
    """Python's `hashlib.blake2s`, a class: `Hashlib.blake2s(b"x", digest_size=16)`."""

    __slots__ = ()

    _native_class = hashlib.blake2s

    SALT_SIZE = Int(hashlib.blake2s.SALT_SIZE)
    PERSON_SIZE = Int(hashlib.blake2s.PERSON_SIZE)
    MAX_KEY_SIZE = Int(hashlib.blake2s.MAX_KEY_SIZE)
    MAX_DIGEST_SIZE = Int(hashlib.blake2s.MAX_DIGEST_SIZE)


def _wrapped(native: object) -> HASH | HASHXOF:
    # The native's own class decides, as `type(h).__name__` does in Python.
    # BLAKE2 never reaches here: `blake2b` and `blake2s` build their own.
    if type(native).__name__ == "HASHXOF":
        return HASHXOF._of(native)
    return HASH._of(native)


def _constructor(
    algorithm: str,
) -> Callable[..., HASH | HASHXOF]:
    """`Hashlib.<algorithm>(data=b"", *, usedforsecurity=True)`."""
    native = getattr(hashlib, algorithm)

    def construct(data: Data = b"", *, usedforsecurity: Flag = True) -> HASH | HASHXOF:
        return _wrapped(
            _answer(
                native,
                _data(data, algorithm, "data"),
                usedforsecurity=_flag(usedforsecurity, algorithm, "usedforsecurity"),
            )
        )

    construct.__name__ = construct.__qualname__ = algorithm
    return cast("Callable[..., HASH | HASHXOF]", staticmethod(construct))


@final
class Hashlib(Object, name="Hashlib"):
    """Python's `hashlib`, as a class: `Hashlib.sha256(b"poop").hexdigest()`.

    Every name of Python 3.15's `hashlib.__all__`; `file_digest` reads a
    `File` opened as bytes, and takes its digest as a name or a constructor. `algorithms_guaranteed` and `algorithms_available`
    are `frozenset`s: Python's are `set`s, and one shared by every program
    must not be changed by one of them. `tests/test_types/test_hashlib.py`
    holds the class to `hashlib.__all__`.
    """

    __slots__ = ()

    algorithms_guaranteed = FrozenSet(*(Str(a) for a in hashlib.algorithms_guaranteed))
    algorithms_available = FrozenSet(*(Str(a) for a in hashlib.algorithms_available))

    blake2b = blake2b
    blake2s = blake2s

    md5 = _constructor("md5")
    sha1 = _constructor("sha1")
    sha224 = _constructor("sha224")
    sha256 = _constructor("sha256")
    sha384 = _constructor("sha384")
    sha512 = _constructor("sha512")
    sha3_224 = _constructor("sha3_224")
    sha3_256 = _constructor("sha3_256")
    sha3_384 = _constructor("sha3_384")
    sha3_512 = _constructor("sha3_512")
    shake_128 = _constructor("shake_128")
    shake_256 = _constructor("shake_256")

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Hashlib has no instances — send its functions to the class, "
            'as in Hashlib.sha256(b"poop")'
        )

    @staticmethod
    def new(
        name: Str,
        data: Data = b"",
        *,
        usedforsecurity: Flag = True,
        **kwargs: object,
    ) -> HASH | HASHXOF | blake2b | blake2s:
        algorithm = _name(name, "new", "name")
        # `hashlib.new` hands its keywords to the constructor it picks, and
        # only BLAKE2's take any beyond `usedforsecurity`.
        if algorithm in {"blake2b", "blake2s"}:
            blake = blake2b if algorithm == "blake2b" else blake2s
            return blake(
                data, usedforsecurity=usedforsecurity, **cast("dict[str, Any]", kwargs)
            )
        if kwargs:
            raise mirrors.TypeError(
                f"#new's {next(iter(kwargs))} is not a parameter of {algorithm}"
            )
        return _wrapped(
            _answer(
                hashlib.new,
                algorithm,
                _data(data, "new", "data"),
                usedforsecurity=_flag(usedforsecurity, "new", "usedforsecurity"),
            )
        )

    @staticmethod
    def pbkdf2_hmac(
        hash_name: Str,
        password: Data,
        salt: Data,
        iterations: Count,
        dklen: Count | NoneClass | None = None,
    ) -> Bytes:
        return Bytes(
            _answer(
                hashlib.pbkdf2_hmac,
                _name(hash_name, "pbkdf2_hmac", "hash_name"),
                _data(password, "pbkdf2_hmac", "password"),
                _data(salt, "pbkdf2_hmac", "salt"),
                an_int(iterations, "pbkdf2_hmac", "iterations"),
                an_int(dklen, "pbkdf2_hmac", "dklen", None),
            )
        )

    @staticmethod
    def scrypt(  # noqa: PLR0913 — hashlib.scrypt's own parameters
        password: Data,
        *,
        salt: Data,
        n: Count,
        r: Count,
        p: Count,
        maxmem: Count = 0,
        dklen: Count = 64,
    ) -> Bytes:
        return Bytes(
            _answer(
                hashlib.scrypt,
                _data(password, "scrypt", "password"),
                salt=_data(salt, "scrypt", "salt"),
                n=an_int(n, "scrypt", "n"),
                r=an_int(r, "scrypt", "r"),
                p=an_int(p, "scrypt", "p"),
                maxmem=an_int(maxmem, "scrypt", "maxmem"),
                dklen=an_int(dklen, "scrypt", "dklen"),
            )
        )

    @staticmethod
    def file_digest(fileobj: File, digest: Digest, /) -> HASH | blake2b | blake2s:
        # circular: path_ imports file, and block imports the types this one does
        from poop.types.block import Block  # noqa: PLC0415
        from poop.types.file import File  # noqa: PLC0415
        from poop.types.path_ import answer  # noqa: PLC0415

        held = filelike(fileobj)
        if isinstance(fileobj, File) and fileobj._binary:
            held = fileobj._file
        if held is None:
            raise mirrors.TypeError(
                "#file_digest's fileobj must be a file opened as bytes, "
                f"got {_kind(fileobj)}"
            )
        target = digest._fn if isinstance(digest, Block) else digest
        if isinstance(digest, Str):
            name = digest._value
        elif target in (blake2b, blake2s):
            name = cast("type", target).__name__
        else:
            name = next(
                (
                    n
                    for n, v in vars(Hashlib).items()
                    if n in hashlib.algorithms_guaranteed
                    and getattr(v, "__func__", None) is target
                ),
                "",
            )
        if not name:
            raise mirrors.TypeError(
                "#file_digest's digest must be a str or one of Hashlib's "
                f"constructors, got {_kind(digest)}"
            )
        made = Hashlib.new(Str(name))
        native = held
        while chunk := answer(native.read, 2**18):
            made._native.update(chunk)
        return cast("HASH | blake2b | blake2s", made)
