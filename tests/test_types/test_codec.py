"""`encode`/`decode` take every encoding and handler CPython has.

The argument's kind is checked before CPython reads it; its value is CPython's
to judge, and a failure is CPython's own exception and sentence (ADR 297).
"""

import codecs
from typing import TYPE_CHECKING, Any

import pytest

from poop.interpreter import Interpreter
from poop.types import codecs_
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.int import Int
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Callable

_ENCODINGS = [
    "utf-8",
    "utf8",
    "UTF-8",
    "utf-16",
    "latin-1",
    "latin1",
    "iso-8859-1",
    "ascii",
    "us-ascii",
    "UTF_8",
]


@pytest.mark.parametrize("encoding", _ENCODINGS)
def test_accepted_encodings_round_trip(encoding: str) -> None:
    encoded = Str("abc").encode(Str(encoding))
    assert isinstance(encoded, Bytes)
    assert encoded.decode(Str(encoding)) == Str("abc")


@pytest.mark.parametrize(("handler", "expected"), [("ignore", b""), ("replace", b"?")])
def test_accepted_error_handlers_reach_the_codec(handler: str, expected: bytes) -> None:
    assert Str("é").encode(Str("ascii"), Str(handler)) == Bytes(expected)


def test_strict_is_the_default_handler() -> None:
    with pytest.raises(UnicodeEncodeError, match="'ascii' codec can't encode"):
        Str("é").encode(Str("ascii"))


def test_a_failed_decode_is_python_s_unicode_decode_error() -> None:
    with pytest.raises(UnicodeDecodeError, match="can't decode byte 0xff"):
        Bytes(b"\xff\xfe").decode(Str("utf-8"))
    with pytest.raises(UnicodeDecodeError, match="can't decode byte 0xff"):
        ByteArray(bytearray(b"\xff")).decode(Str("utf-8"))


@pytest.mark.parametrize("encoding", ["cp1252", "utf-32", "koi8-r", "UTF_8", "u8"])
def test_every_text_encoding_python_has_is_taken(encoding: str) -> None:
    encoded = Str("abc").encode(Str(encoding))
    assert encoded.decode(Str(encoding)) == Str("abc")


@pytest.mark.parametrize(
    ("handler", "expected"),
    [
        ("namereplace", b"\\N{LATIN SMALL LETTER E WITH ACUTE}"),
        ("backslashreplace", b"\\xe9"),
        ("xmlcharrefreplace", b"&#233;"),
    ],
)
def test_every_error_handler_python_has_is_taken(handler: str, expected: bytes) -> None:
    assert Str("é").encode(Str("ascii"), Str(handler)) == Bytes(expected)


def test_an_unknown_encoding_is_python_s_lookup_error() -> None:
    with pytest.raises(LookupError, match="unknown encoding: nope"):
        Str("a").encode(Str("nope"))


def test_a_codec_that_is_not_a_text_encoding_points_at_codecs() -> None:
    # Python's own advice, which POOP can now follow: `Codecs.encode`.
    with pytest.raises(LookupError, match="'rot13' is not a text encoding"):
        Str("a").encode(Str("rot13"))


def test_an_unknown_error_handler_is_python_s_lookup_error() -> None:
    with pytest.raises(LookupError, match="unknown error handler name 'nope'"):
        Str("é").encode(Str("ascii"), Str("nope"))


def test_a_program_s_codec_refusing_its_arguments_is_refused_as_it_said(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # CPython's own wrong-kind sentences are reworded; a refusal that is not
    # one of them, such as the block's arity, reaches the program unchanged.
    source = (
        'bare = lambda name: Codecs.CodecInfo(lambda: (b"", 0), lambda: ("", 0))\n'
        "Codecs.register(bare)\n"
        'Try(lambda: "ab".encode("bare"))'
        ".except_(TypeError, lambda e: e.message().print()).run()\n"
        'Try(lambda: b"ab".decode("bare"))'
        ".except_(TypeError, lambda e: e.message().print()).run()\n"
        "Codecs.unregister(bare)\n"
    )
    try:
        Interpreter().run_source(source)
    finally:
        # The registry is the process's: leave no search block behind.
        for search in list(codecs_._searches):
            codecs_._searches.remove(search)
            codecs.unregister(search)
    assert capsys.readouterr().out == (
        "block expects 0 arguments, got 1\nblock expects 0 arguments, got 1\n"
    )


def test_the_default_encoding_is_still_utf_8() -> None:
    assert Str("é").encode() == Bytes("é".encode())


# --- the argument's kind, before its value ---
#
# The table is read by lowercasing the argument, so a non-text one answered
# `'int' object has no attribute 'lower'`: the wrapper naming the Python
# method it happens to call, one guard short of the family in `_argument.py`.


@pytest.mark.parametrize(
    ("send", "selector"),
    [
        pytest.param(lambda arg: Str("abc").encode(arg), "encode", id="str"),
        pytest.param(lambda arg: Bytes(b"ab").decode(arg), "decode", id="bytes"),
        pytest.param(
            lambda arg: ByteArray(bytearray(b"ab")).decode(arg),
            "decode",
            id="bytearray",
        ),
    ],
)
def test_a_non_text_encoding_is_refused_by_its_kind(
    send: Callable[[Any], object], selector: str
) -> None:
    with pytest.raises(TypeError, match=f"^#{selector} expects a str, got an int$"):
        send(Int(1))


def test_a_bytes_encoding_is_refused_too() -> None:
    # `kinds=(str,)`: accepting `b"utf-8"` here would only move the refusal
    # into the branch that reports an unknown *value*.
    with pytest.raises(TypeError, match="^#encode expects a str, got a bytes$"):
        Str("abc").encode(Bytes(b"utf-8"))  # ty: ignore[invalid-argument-type]


def test_a_non_text_error_handler_is_refused_by_its_kind() -> None:
    # A ValueError about `1` said the handler was unknown, which describes a
    # wrong-typed argument as a wrong-valued one.
    with pytest.raises(TypeError, match="^#encode expects a str, got an int$"):
        Str("abc").encode(Str("utf-8"), Int(1))  # ty: ignore[invalid-argument-type]
