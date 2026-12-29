"""`Codecs`, the injected class that mirrors part of Python's `codecs` module.

Built as `Base64` is
(`doc/adr/0167-codecs-is-an-injected-class-mirroring-part-of-the-codecs-module.md`),
over every codec Python's registry holds, as `str.encode` is
(`doc/adr/0214-text-is-coded-in-every-encoding-python-has.md`): `encode`,
`decode`, `lookup`, the incremental codecs and the byte-order marks. A
program builds its own codec as a `CodecInfo` over its blocks and adds it with
`register`
(`doc/adr/0215-a-program-registers-its-own-codec.md`), and adds and reads
error handlers with `register_error`, `lookup_error` and Python's six
`*_errors` functions
(`doc/adr/0216-a-program-adds-and-reads-error-handlers.md`). `open` and the
stream classes are left out, since a file is opened by its `Path`.
"""

import codecs
from typing import TYPE_CHECKING, Any, Never, cast, final
lazy from collections.abc import Callable

from poop.types import mirrors
from poop.types._argument import a_block, a_collection, an_int
from poop.types._bridge import to_poop, to_python
from poop.types._codec import encoding_name, handler_name, named_handler
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import BUFFERS, _faithful
from poop.types._unwrap import _is_absent, as_flag
from poop.types.block import Block
from poop.types.bytes import Bytes
from poop.types.error import Error
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
lazy from poop.types.boolean import Boolean

if TYPE_CHECKING:
    from poop.types.int import Int
    from poop.types.none import NoneClass
    from poop.types.tuple import Tuple

    type Flag = Boolean | bool


def _data(value: object, selector: str) -> Any:  # noqa: ANN401 — a codec takes either
    """What a codec is handed: text or bytes, as a program's codec may take
    either (`rot13` codes text, `base64` bytes)."""
    raw = _faithful(value)
    if isinstance(raw, (str, bytes, bytearray)):
        return raw
    if isinstance(raw, BUFFERS):
        return bytes(raw)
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
    except TypeError as exc:
        reraise_programs_own(exc)
        if _raised_by_a_program(exc):
            raise
        kind = "Str" if isinstance(data, str) else "Bytes"
        raise mirrors.TypeError(
            f"#{selector}: this codec does not take {article(kind)}"
        ) from None


def _poop(value: object) -> Object:
    """A codec's answer as the POOP value it is."""
    return cast("Object", to_poop(value))


def _handed(value: object) -> Object:
    """What the codec machinery hands a program's block, as a POOP value.

    `bytes.decode` hands a codec a `memoryview` over its bytes, which POOP
    does not mirror: the block is handed the bytes.
    """
    return _poop(bytes(value) if isinstance(value, memoryview) else value)


class _Coding:
    """A program's `encode` or `decode` block, as the codec machinery calls it.

    Handed the text or bytes and, when the caller named one, the error
    handler, as Python hands its codec functions; the block's answer, a
    `(result, length consumed)` tuple, crosses back as the natives it holds.
    """

    __slots__ = ("block",)

    def __init__(self, block: Callable[..., object]) -> None:
        self.block = block

    def __call__(self, *arguments: object) -> object:
        return to_python(self.block(*(_handed(a) for a in arguments)))


class _Incremental:
    """A program's incremental coder, as the codec machinery calls it.

    The program's object answers `encode(input, final)` or
    `decode(input, final)`; `reset`, `getstate` and `setstate` are optional,
    and default to what Python's base classes do when the object does not
    answer them.
    """

    __slots__ = ("_coder", "errors")

    _state: object = 0

    def __init__(self, coder: object, errors: str) -> None:
        self._coder = coder
        self.errors = errors

    def encode(self, input: object, final: bool = False) -> object:  # noqa: A002 — the codec protocol's names
        return to_python(
            cast("Any", self._coder).encode(_handed(input), to_poop(final))
        )

    def decode(self, input: object, final: bool = False) -> object:  # noqa: A002 — the codec protocol's names
        return to_python(
            cast("Any", self._coder).decode(_handed(input), to_poop(final))
        )

    def reset(self) -> None:
        reset = getattr(self._coder, "reset", None)
        if reset is not None:
            reset()

    def getstate(self) -> object:
        getstate = getattr(self._coder, "getstate", None)
        return self._state if getstate is None else to_python(getstate())

    def setstate(self, state: object) -> None:
        setstate = getattr(self._coder, "setstate", None)
        if setstate is not None:
            setstate(_poop(state))


class _IncrementalDecoding(_Incremental):
    """A decoder's state is `(buffered bytes, flags)`, as Python's base says."""

    __slots__ = ()

    _state = (b"", 0)


class _Factory:
    """A program's incremental coder factory: called with the error handler."""

    __slots__ = ("block", "kind")

    def __init__(self, block: Callable[..., object], kind: type[_Incremental]) -> None:
        self.block = block
        self.kind = kind

    def __call__(self, errors: str = "strict") -> _Incremental:
        return self.kind(self.block(Str(errors)), errors)


class _Search:
    """A program's search block, as Python's codec registry calls it."""

    __slots__ = ("block",)

    def __init__(self, block: Callable[..., object]) -> None:
        self.block = block

    def __call__(self, name: str) -> codecs.CodecInfo | None:
        answer = self.block(Str(name))
        if _is_absent(answer):
            return None
        if isinstance(answer, CodecInfo):
            return answer._native
        raise mirrors.TypeError(
            "a search block Codecs.register was handed must answer a CodecInfo "
            f"or None, got {article(type(answer).__name__)}"
        )


class _Handler:
    """A program's error handler, as the codec machinery calls it.

    Handed the `Unicode*` error as the `Error` an `except_` handler is
    handed, and answering a `(replacement, position)` tuple, which crosses
    back as the natives it holds for CPython to check.
    """

    __slots__ = ("block",)

    def __init__(self, block: Callable[..., object]) -> None:
        self.block = block

    def __call__(self, exception: BaseException) -> object:
        return to_python(self.block(Error(exception)))


def _caught(value: object, selector: str) -> BaseException:
    """The exception a handler function is handed: a caught one, or one built."""
    if isinstance(value, Error):
        return value._exception
    if isinstance(value, BaseException):
        return value
    raise mirrors.TypeError(
        f"#{selector} expects a UnicodeError, got {article(type(value).__name__)}"
    )


def _handled(
    handler: Callable[[Any], object],
    exception: object,
    selector: str,
) -> Tuple:
    """What one of Python's handlers answers, as a POOP `(replacement, position)`."""
    return cast(
        "Tuple", _poop(handler(cast("UnicodeError", _caught(exception, selector))))
    )


# What runs a program's block inside the codec machinery: a `TypeError` with
# one of these frames in its traceback was raised by the program, not by a
# codec refusing the kind of data it was handed.
_PROGRAM_FRAMES = frozenset(
    {
        _Coding.__call__.__code__,
        _Incremental.encode.__code__,
        _Incremental.decode.__code__,
        _Incremental.reset.__code__,
        _Incremental.getstate.__code__,
        _Incremental.setstate.__code__,
        _Factory.__call__.__code__,
        _Search.__call__.__code__,
        _Handler.__call__.__code__,
    }
)


def _raised_by_a_program(exc: BaseException) -> bool:
    traceback = exc.__traceback__
    while traceback is not None:
        if traceback.tb_frame.f_code in _PROGRAM_FRAMES:
            return True
        traceback = traceback.tb_next
    return False


# What `Codecs.register` added, in order, so `unregister` removes the search
# function registered for the block it is handed, as Python's removes the
# function itself.
_searches: list[_Search] = []


# How a program writes a codec, for the refusal of an argument that is none.
_CODEC_INFO = "lambda text: …, lambda data: …"


def _incremental(
    value: object, role: str, keyword: str
) -> Callable[..., object] | None:
    if _is_absent(value):
        return None
    return a_block(
        value,
        "CodecInfo",
        role,
        spelt=f"{_CODEC_INFO}, {keyword}=lambda errors: …",
    )


def _filled(piece: object) -> bool:
    """Whether an incremental coder's piece holds anything to keep."""
    raw = _faithful(piece)
    return not isinstance(raw, (str, bytes, bytearray)) or len(raw) > 0


def _errors(value: object, selector: str) -> str:
    return "strict" if _is_absent(value) else handler_name(value, selector)


def _flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


@final
class CodecInfo(Object, name="CodecInfo"):
    """A codec: what `Codecs.lookup` answers, and what a program builds.

    `Codecs.CodecInfo(encode, decode, name="mine")` builds one over two
    blocks, as Python's `codecs.CodecInfo` does over two functions: each is
    handed the text or bytes, and the error handler when the caller named
    one, and answers a `(result, length consumed)` tuple. The incremental
    coders are blocks over the error handler answering an object that answers
    `encode(input, final)` or `decode(input, final)`. The stream reader and
    writer take a class POOP does not mirror, and are left out
    (`doc/adr/0215-a-program-registers-its-own-codec.md`).
    """

    __slots__ = ("_native",)

    _native: codecs.CodecInfo

    def __init__(  # noqa: PLR0913, PLR0917 — Python's seven arguments, in its order
        self,
        encode: object,
        decode: object,
        streamreader: object = None,
        streamwriter: object = None,
        incrementalencoder: object = None,
        incrementaldecoder: object = None,
        name: object = None,
    ) -> None:
        if not (_is_absent(streamreader) and _is_absent(streamwriter)):
            raise mirrors.TypeError(
                "#CodecInfo takes no stream reader or writer — "
                "Path.open reads and writes a file in any codec"
            )
        encoder = _incremental(
            incrementalencoder, "an incremental encoder", "incrementalencoder"
        )
        decoder = _incremental(
            incrementaldecoder, "an incremental decoder", "incrementaldecoder"
        )
        # The adapters answer what the program's blocks answer, which the
        # codec machinery checks as it would a Python codec's; typeshed's
        # protocols promise the kinds before that check.
        native: Any = codecs.CodecInfo
        self._native = native(
            _Coding(a_block(encode, "CodecInfo", "an encoder", spelt=_CODEC_INFO)),
            _Coding(a_block(decode, "CodecInfo", "a decoder", spelt=_CODEC_INFO)),
            incrementalencoder=(
                None if encoder is None else _Factory(encoder, _Incremental)
            ),
            incrementaldecoder=(
                None if decoder is None else _Factory(decoder, _IncrementalDecoding)
            ),
            name=None if _is_absent(name) else encoding_name(name, "CodecInfo"),
        )

    @classmethod
    def _of(cls, native: codecs.CodecInfo) -> CodecInfo:
        info = object.__new__(cls)
        info._native = native
        return info

    @property
    def name(self) -> Str | NoneClass:
        name = self._native.name
        return none if name is None else Str(name)

    def encode(self, input: object, errors: object = None) -> Object:  # noqa: A002 — codecs' own name
        return self._coding(self._native.encode, input, errors, "encode")

    def decode(self, input: object, errors: object = None) -> Object:  # noqa: A002 — codecs' own name
        return self._coding(self._native.decode, input, errors, "decode")

    @staticmethod
    def _coding(
        coder: Callable[..., object],
        data: object,
        errors: object,
        selector: str,
    ) -> Object:
        # The handler goes to the codec only when the program named one, as
        # Python's `info.encode(text)` calls the codec's function with the
        # text alone.
        handler = named_handler(None if _is_absent(errors) else errors, selector)
        return _poop(_coded(coder, data, selector, *handler))

    def __str__(self) -> str:
        return f"<{type(self).__name__} {self._native.name!r}>"


@final
class IncrementalEncoder(Object, name="IncrementalEncoder"):
    """Encodes text handed in pieces: `Codecs.getincrementalencoder("utf-8")()`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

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
        self._native.reset()
        return none

    def getstate(self) -> Object:
        return _poop(self._native.getstate())

    def setstate(self, state: Int | int) -> NoneClass:
        self._native.setstate(an_int(state, "setstate", "state"))
        return none

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class IncrementalDecoder(Object, name="IncrementalDecoder"):
    """Decodes bytes handed in pieces: `Codecs.getincrementaldecoder("utf-8")()`.

    A character split across two pieces is held until the next one completes
    it, as Python's is.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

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
        self._native.reset()
        return none

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class Codecs(Object, name="Codecs"):
    """Python's `codecs`, as a class: `Codecs.encode("olá", "utf-8")`.

    Every name in Python 3.15's `codecs.__all__` but those ADR 167 leaves out,
    and `unregister`.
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

    CodecInfo = CodecInfo

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Codecs has no instances — send its functions to the class, "
            'as in Codecs.encode("olá", "utf-8")'
        )

    @staticmethod
    def encode(
        obj: object, encoding: object = "utf-8", errors: object = None
    ) -> Object:
        return _poop(
            _coded(
                codecs.encode,
                obj,
                "encode",
                encoding_name(encoding, "encode"),
                *named_handler(None if _is_absent(errors) else errors, "encode"),
            )
        )

    @staticmethod
    def decode(
        obj: object, encoding: object = "utf-8", errors: object = None
    ) -> Object:
        return _poop(
            _coded(
                codecs.decode,
                obj,
                "decode",
                encoding_name(encoding, "decode"),
                *named_handler(None if _is_absent(errors) else errors, "decode"),
            )
        )

    @staticmethod
    def register(search_function: object) -> NoneClass:
        """Add a search block to Python's codec registry, as Python does.

        The registry is the process's, as Python's is: a codec a program
        registers is found by every later lookup until it is unregistered.
        """
        search = _Search(
            a_block(
                search_function,
                "register",
                "a block over an encoding's name",
                param="name",
            )
        )
        _searches.append(search)
        codecs.register(search)
        return none

    @staticmethod
    def unregister(search_function: object) -> NoneClass:
        """Remove the search block `register` added; nothing when there is none."""
        for search in _searches:
            if search.block is search_function:
                _searches.remove(search)
                codecs.unregister(search)
                break
        return none

    @staticmethod
    def register_error(name: object, error_handler: object) -> NoneClass:
        """Add an error handler to Python's process-wide registry, as Python does.

        The block is handed the `Unicode*` error, as an `except_` handler is,
        and answers `(replacement, position)`: the text or bytes to put in
        place of what failed, and where to go on.
        """
        handler = _Handler(
            a_block(
                error_handler,
                "register_error",
                "a block over a UnicodeError",
                spelt="name, lambda error: …",
            )
        )
        # The adapter answers what the block answers, which CPython checks
        # as it checks a Python handler's answer.
        codecs.register_error(
            handler_name(name, "register_error"), cast("Any", handler)
        )
        return none

    @staticmethod
    def lookup_error(name: object) -> object:
        """The handler registered as `name`: the program's own block, or a block
        over one of Python's."""
        native = codecs.lookup_error(handler_name(name, "lookup_error"))
        if isinstance(native, _Handler):
            return native.block
        return Block(lambda exception: _handled(native, exception, "lookup_error"))

    @staticmethod
    def strict_errors(exception: object) -> Never:
        # Python's raises the error it is handed; typeshed says it answers.
        return cast(
            "Never",
            codecs.strict_errors(
                cast("UnicodeError", _caught(exception, "strict_errors"))
            ),
        )

    @staticmethod
    def ignore_errors(exception: object) -> Tuple:
        return _handled(codecs.ignore_errors, exception, "ignore_errors")

    @staticmethod
    def replace_errors(exception: object) -> Tuple:
        return _handled(codecs.replace_errors, exception, "replace_errors")

    @staticmethod
    def xmlcharrefreplace_errors(exception: object) -> Tuple:
        return _handled(
            codecs.xmlcharrefreplace_errors, exception, "xmlcharrefreplace_errors"
        )

    @staticmethod
    def backslashreplace_errors(exception: object) -> Tuple:
        return _handled(
            codecs.backslashreplace_errors, exception, "backslashreplace_errors"
        )

    @staticmethod
    def namereplace_errors(exception: object) -> Tuple:
        return _handled(codecs.namereplace_errors, exception, "namereplace_errors")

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
