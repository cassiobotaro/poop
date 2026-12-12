"""`Codecs`, the injected class that mirrors part of Python's `codecs` module.

Built as `Base64` is
(`doc/adr/0238-codecs-is-an-injected-class-mirroring-part-of-the-codecs-module.md`),
over every codec Python's registry holds, as `str.encode` is
(`doc/adr/0297-text-is-coded-in-every-encoding-python-has.md`): `encode`,
`decode`, `lookup`, the incremental codecs and the byte-order marks. `open`
and the stream classes are left out, since a file is opened by its `Path`.
"""

import codecs
from typing import TYPE_CHECKING, Any, Never, cast, final
lazy from collections.abc import Callable

from poop.types import mirrors
from poop.types._argument import a_collection, an_int
from poop.types._bridge import to_poop
from poop.types._codec import encoding_name, handler_name
from poop.types._message import article
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.block import Block
from poop.types.boolean import Boolean
from poop.types.bytes import Bytes
from poop.types.int import Int
from poop.types.list import List
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from poop.types.none import NoneClass

    type Flag = Boolean | bool


def _data(value: object, selector: str) -> Any:  # noqa: ANN401 — a codec takes either
    """What a codec is handed: text or bytes, as a program's codec may take
    either (`rot13` codes text, `base64` bytes)."""
    raw = _faithful(value)
    if isinstance(raw, memoryview):
        return bytes(raw)
    if isinstance(raw, (str, bytes, bytearray)):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects a str or bytes, got {article(type(value).__name__)}"
    )


def _coded(
    coder: Callable[..., Any],
    value: object,
    selector: str,
    *rest: object,
) -> Any:  # noqa: ANN401 — a codec answers what it codes
    """`coder` run over `value`, its refusal of the data's kind in POOP's words.

    Each codec takes text or bytes, not both (`utf-8` encodes text, `base64`
    bytes), and CPython names the one it wanted in a sentence about its own
    functions (`utf_8_encode() argument 1 must be str`), so the refusal names
    the kind the program handed instead.
    """
    data = _data(value, selector)
    try:
        return coder(data, *rest)
    except TypeError:
        kind = "Str" if isinstance(data, str) else "Bytes"
        raise mirrors.TypeError(
            f"#{selector}: this codec does not take {article(kind)}"
        ) from None


def _poop(value: object) -> Object:
    """A codec's answer as the POOP value it is."""
    return cast("Object", to_poop(value))


def _filled(piece: object) -> bool:
    """Whether an incremental coder's piece holds anything to keep."""
    raw = _faithful(piece)
    return not isinstance(raw, (str, bytes, bytearray)) or len(raw) > 0


def _errors(value: object, selector: str) -> str:
    return "strict" if _is_absent(value) else handler_name(value, selector)


def _flag(value: object, selector: str, role: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, Boolean):
        return bool(value)
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


@final
class CodecInfo(Object, name="CodecInfo"):
    """What `Codecs.lookup` answers about a codec."""

    __slots__ = ("_native",)

    _native: codecs.CodecInfo

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "CodecInfo has no constructor — Codecs.lookup answers one"
        )

    @classmethod
    def _of(cls, native: codecs.CodecInfo) -> CodecInfo:
        info = object.__new__(cls)
        info._native = native
        return info

    @property
    def name(self) -> Str:
        return Str(self._native.name)

    def encode(self, input: object, errors: object = "strict") -> Tuple:  # noqa: A002 — codecs' own name
        return self._coding(self._native.encode, input, errors, "encode")

    def decode(self, input: object, errors: object = "strict") -> Tuple:  # noqa: A002 — codecs' own name
        return self._coding(self._native.decode, input, errors, "decode")

    @staticmethod
    def _coding(
        coder: Callable[..., tuple[object, int]],
        data: object,
        errors: object,
        selector: str,
    ) -> Tuple:
        answer = _coded(coder, data, selector, _errors(errors, selector))
        return Tuple(*(_poop(part) for part in answer))

    def __str__(self) -> str:
        return f"<CodecInfo {self._native.name!r}>"


@final
class IncrementalEncoder(Object, name="IncrementalEncoder"):
    """Encodes text handed in pieces: `Codecs.getincrementalencoder("utf-8")()`."""

    __slots__ = ("_native",)

    _native: codecs.IncrementalEncoder

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "IncrementalEncoder has no constructor — "
            "the block Codecs.getincrementalencoder answers builds one"
        )

    @classmethod
    def _of(cls, name: str, errors: str) -> IncrementalEncoder:
        coder = object.__new__(cls)
        coder._native = codecs.getincrementalencoder(name)(errors)
        return coder

    def encode(self, input: object, final: Flag = False) -> Object:  # noqa: A002 — codecs' own names
        return _poop(
            _coded(
                self._native.encode, input, "encode", _flag(final, "encode", "final")
            )
        )

    def reset(self) -> NoneClass:
        from poop.types.none import none  # noqa: PLC0415 — only here

        self._native.reset()
        return none

    def getstate(self) -> Int | Str:
        state = self._native.getstate()
        return Int(state) if isinstance(state, int) else Str(state)

    def setstate(self, state: Int | int) -> NoneClass:
        from poop.types.none import none  # noqa: PLC0415 — only here

        self._native.setstate(an_int(state, "setstate", "state"))
        return none

    def __str__(self) -> str:
        return "<IncrementalEncoder>"


@final
class IncrementalDecoder(Object, name="IncrementalDecoder"):
    """Decodes bytes handed in pieces: `Codecs.getincrementaldecoder("utf-8")()`.

    A character split across two pieces is held until the next one completes
    it, as Python's is.
    """

    __slots__ = ("_native",)

    _native: codecs.IncrementalDecoder

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "IncrementalDecoder has no constructor — "
            "the block Codecs.getincrementaldecoder answers builds one"
        )

    @classmethod
    def _of(cls, name: str, errors: str) -> IncrementalDecoder:
        coder = object.__new__(cls)
        coder._native = codecs.getincrementaldecoder(name)(errors)
        return coder

    def decode(self, input: object, final: Flag = False) -> Object:  # noqa: A002 — codecs' own names
        return _poop(
            _coded(
                self._native.decode, input, "decode", _flag(final, "decode", "final")
            )
        )

    def reset(self) -> NoneClass:
        from poop.types.none import none  # noqa: PLC0415 — only here

        self._native.reset()
        return none

    def __str__(self) -> str:
        return "<IncrementalDecoder>"


@final
class Codecs(Object, name="Codecs"):
    """Python's `codecs`, as a class: `Codecs.encode("olá", "utf-8")`.

    Every name in Python 3.15's `codecs.__all__` but those ADR 238 leaves out.
    `tests/test_types/test_codecs.py` holds the class to the rest, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    BOM = Bytes(codecs.BOM)
    BOM_BE = Bytes(codecs.BOM_BE)
    BOM_LE = Bytes(codecs.BOM_LE)
    BOM32_BE = Bytes(codecs.BOM32_BE)
    BOM32_LE = Bytes(codecs.BOM32_LE)
    BOM64_BE = Bytes(codecs.BOM64_BE)
    BOM64_LE = Bytes(codecs.BOM64_LE)
    BOM_UTF8 = Bytes(codecs.BOM_UTF8)
    BOM_UTF16 = Bytes(codecs.BOM_UTF16)
    BOM_UTF16_LE = Bytes(codecs.BOM_UTF16_LE)
    BOM_UTF16_BE = Bytes(codecs.BOM_UTF16_BE)
    BOM_UTF32 = Bytes(codecs.BOM_UTF32)
    BOM_UTF32_LE = Bytes(codecs.BOM_UTF32_LE)
    BOM_UTF32_BE = Bytes(codecs.BOM_UTF32_BE)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Codecs has no instances — send its functions to the class, "
            'as in Codecs.encode("olá", "utf-8")'
        )

    @staticmethod
    def encode(
        obj: object, encoding: object = "utf-8", errors: object = "strict"
    ) -> Object:
        return _poop(
            _coded(
                codecs.encode,
                obj,
                "encode",
                encoding_name(encoding, "encode"),
                _errors(errors, "encode"),
            )
        )

    @staticmethod
    def decode(
        obj: object, encoding: object = "utf-8", errors: object = "strict"
    ) -> Object:
        return _poop(
            _coded(
                codecs.decode,
                obj,
                "decode",
                encoding_name(encoding, "decode"),
                _errors(errors, "decode"),
            )
        )

    @staticmethod
    def lookup(encoding: object) -> CodecInfo:
        return CodecInfo._of(codecs.lookup(encoding_name(encoding, "lookup")))

    @staticmethod
    def getencoder(encoding: object) -> Block:
        return Block(Codecs.lookup(encoding).encode)

    @staticmethod
    def getdecoder(encoding: object) -> Block:
        return Block(Codecs.lookup(encoding).decode)

    @staticmethod
    def getincrementalencoder(encoding: object) -> Block:
        name = encoding_name(encoding, "getincrementalencoder")
        codecs.getincrementalencoder(name)
        return Block(
            lambda errors="strict": IncrementalEncoder._of(
                name, _errors(errors, "getincrementalencoder")
            )
        )

    @staticmethod
    def getincrementaldecoder(encoding: object) -> Block:
        name = encoding_name(encoding, "getincrementaldecoder")
        codecs.getincrementaldecoder(name)
        return Block(
            lambda errors="strict": IncrementalDecoder._of(
                name, _errors(errors, "getincrementaldecoder")
            )
        )

    @staticmethod
    def iterencode(
        iterator: object, encoding: object, errors: object = "strict"
    ) -> List:
        coder = IncrementalEncoder._of(
            encoding_name(encoding, "iterencode"), _errors(errors, "iterencode")
        )
        pieces: list[Object] = [
            coder.encode(item) for item in a_collection(iterator, "iterencode")
        ]
        pieces.append(coder.encode(Str(""), True))
        return List(*(piece for piece in pieces if _filled(piece)))

    @staticmethod
    def iterdecode(
        iterator: object, encoding: object, errors: object = "strict"
    ) -> List:
        coder = IncrementalDecoder._of(
            encoding_name(encoding, "iterdecode"), _errors(errors, "iterdecode")
        )
        pieces: list[Object] = [
            coder.decode(item) for item in a_collection(iterator, "iterdecode")
        ]
        pieces.append(coder.decode(Bytes(b""), True))
        return List(*(piece for piece in pieces if _filled(piece)))
