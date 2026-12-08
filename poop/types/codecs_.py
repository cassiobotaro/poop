"""`Codecs`, the injected class that mirrors part of Python's `codecs` module.

Built as `Base64` is
(`doc/adr/0238-codecs-is-an-injected-class-mirroring-part-of-the-codecs-module.md`),
and held to the four text encodings and three error handlers every other
message takes (ADR 46): `encode`, `decode`, `lookup`, the incremental codecs
and the byte-order marks. `register`, `open`, the stream classes and the
error-handler functions are left out, since each reaches past those four.
"""

import codecs
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import a_collection, an_int, bytes_like
from poop.types._codec import _refusal, encoded, encoding_name, handler_name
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


def _text(value: object, selector: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects a str, got {article(type(value).__name__)}"
    )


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


def _decode(data: bytes | bytearray | memoryview, name: str, errors: str) -> str:
    try:
        return codecs.decode(bytes(data), name, errors)
    except UnicodeDecodeError as exc:
        raise _refusal(exc, name, "decode") from None


@final
class CodecInfo(Object, name="CodecInfo"):
    """What `Codecs.lookup` answers about one of the four encodings."""

    __slots__ = ("_name",)

    _name: str

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "CodecInfo has no constructor — Codecs.lookup answers one"
        )

    @classmethod
    def _of(cls, name: str) -> CodecInfo:
        info = object.__new__(cls)
        info._name = name
        return info

    @property
    def name(self) -> Str:
        return Str(codecs.lookup(self._name).name)

    def encode(self, input: object, errors: object = "strict") -> Tuple:  # noqa: A002 — codecs' own name
        text = _text(input, "encode")
        return Tuple(
            Bytes(encoded(text, self._name, _errors(errors, "encode"))), Int(len(text))
        )

    def decode(self, input: object, errors: object = "strict") -> Tuple:  # noqa: A002 — codecs' own name
        data = bytes_like(input, "decode")
        return Tuple(
            Str(_decode(data, self._name, _errors(errors, "decode"))), Int(len(data))
        )

    def __str__(self) -> str:
        return f"<CodecInfo {codecs.lookup(self._name).name!r}>"


@final
class IncrementalEncoder(Object, name="IncrementalEncoder"):
    """Encodes text handed in pieces: `Codecs.getincrementalencoder("utf-8")()`."""

    __slots__ = ("_name", "_native")

    _name: str
    _native: codecs.IncrementalEncoder

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "IncrementalEncoder has no constructor — "
            "the block Codecs.getincrementalencoder answers builds one"
        )

    @classmethod
    def _of(cls, name: str, errors: str) -> IncrementalEncoder:
        coder = object.__new__(cls)
        coder._name = name
        coder._native = codecs.getincrementalencoder(name)(errors)
        return coder

    def encode(self, input: object, final: Flag = False) -> Bytes:  # noqa: A002 — codecs' own names
        text = _text(input, "encode")
        try:
            return Bytes(self._native.encode(text, _flag(final, "encode", "final")))
        except UnicodeEncodeError as exc:
            raise _refusal(exc, self._name, "encode") from None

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

    __slots__ = ("_name", "_native")

    _name: str
    _native: codecs.IncrementalDecoder

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "IncrementalDecoder has no constructor — "
            "the block Codecs.getincrementaldecoder answers builds one"
        )

    @classmethod
    def _of(cls, name: str, errors: str) -> IncrementalDecoder:
        coder = object.__new__(cls)
        coder._name = name
        coder._native = codecs.getincrementaldecoder(name)(errors)
        return coder

    def decode(self, input: object, final: Flag = False) -> Str:  # noqa: A002 — codecs' own names
        data = bytes_like(input, "decode")
        try:
            return Str(self._native.decode(data, _flag(final, "decode", "final")))
        except UnicodeDecodeError as exc:
            raise _refusal(exc, self._name, "decode") from None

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
    ) -> Bytes:
        name = encoding_name(encoding, "encode")
        return Bytes(encoded(_text(obj, "encode"), name, _errors(errors, "encode")))

    @staticmethod
    def decode(
        obj: object, encoding: object = "utf-8", errors: object = "strict"
    ) -> Str:
        name = encoding_name(encoding, "decode")
        return Str(_decode(bytes_like(obj, "decode"), name, _errors(errors, "decode")))

    @staticmethod
    def lookup(encoding: object) -> CodecInfo:
        return CodecInfo._of(encoding_name(encoding, "lookup"))

    @staticmethod
    def getencoder(encoding: object) -> Block:
        info = CodecInfo._of(encoding_name(encoding, "getencoder"))
        return Block(info.encode)

    @staticmethod
    def getdecoder(encoding: object) -> Block:
        info = CodecInfo._of(encoding_name(encoding, "getdecoder"))
        return Block(info.decode)

    @staticmethod
    def getincrementalencoder(encoding: object) -> Block:
        name = encoding_name(encoding, "getincrementalencoder")
        return Block(
            lambda errors="strict": IncrementalEncoder._of(
                name, _errors(errors, "getincrementalencoder")
            )
        )

    @staticmethod
    def getincrementaldecoder(encoding: object) -> Block:
        name = encoding_name(encoding, "getincrementaldecoder")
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
        pieces = [coder.encode(item) for item in a_collection(iterator, "iterencode")]
        pieces.append(coder.encode(Str(""), True))
        return List(*(piece for piece in pieces if len(piece._value)))

    @staticmethod
    def iterdecode(
        iterator: object, encoding: object, errors: object = "strict"
    ) -> List:
        coder = IncrementalDecoder._of(
            encoding_name(encoding, "iterdecode"), _errors(errors, "iterdecode")
        )
        pieces = [coder.decode(item) for item in a_collection(iterator, "iterdecode")]
        pieces.append(coder.decode(Bytes(b""), True))
        return List(*(piece for piece in pieces if len(piece._value)))
