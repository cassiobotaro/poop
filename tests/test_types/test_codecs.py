import codecs

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.codecs_ import Codecs

# Each reaches past the four encodings and three handlers POOP takes, or opens
# a file by its name (ADR 238).
_LEFT_OUT = {
    "register",
    "open",
    "EncodedFile",
    "CodecInfo",
    "Codec",
    "IncrementalEncoder",
    "IncrementalDecoder",
    "StreamReader",
    "StreamWriter",
    "StreamReaderWriter",
    "StreamRecoder",
    "getreader",
    "getwriter",
    "strict_errors",
    "ignore_errors",
    "replace_errors",
    "xmlcharrefreplace_errors",
    "backslashreplace_errors",
    "namereplace_errors",
    "register_error",
    "lookup_error",
}

_BOMS = [name for name in codecs.__all__ if name.startswith("BOM")]


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(kind: str, send: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_codecs_mirrors_codecs_s_all_but_what_reaches_past_four_encodings() -> None:
    mirrored = {name for name in vars(Codecs) if is_message(name)}
    assert mirrored == set(codecs.__all__) - _LEFT_OUT


def test_codecs_is_named_codecs(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Codecs.name().print()", capsys) == "Codecs\n"


def test_codecs_has_no_instances() -> None:
    assert (
        "TypeError: Codecs has no instances — send its functions to the "
        'class, as in Codecs.encode("olá", "utf-8")'
    ) in _refusal("Codecs()")


def test_codecs_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Codecs = 1")


@pytest.mark.parametrize("name", _BOMS)
def test_a_byte_order_mark_is_what_codecs_holds(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Codecs.{name}.print()", capsys) == f"{getattr(codecs, name)!r}\n"


def test_text_is_encoded_and_decoded(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Codecs.encode("olá").print()
Codecs.encode("olá", "latin-1").print()
Codecs.encode("é", "ascii", "replace").print()
Codecs.encode("é", "ascii", errors="ignore").print()
Codecs.decode(b"ol\\xc3\\xa1").print()
Codecs.decode(bytearray(b"ol\\xe1"), "latin1").print()
Codecs.decode(b"\\xff\\xfea\\x00", "utf-16").print()
Codecs.decode(b"a\\xff", "ascii", "replace").print()
"""
    assert _printed(source, capsys) == (
        "b'ol\\xc3\\xa1'\nb'ol\\xe1'\nb'?'\nb''\nolá\nolá\na\na�\n"
    )


def test_a_codec_is_looked_up(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Codecs.lookup("utf8").name.print()
Codecs.lookup("latin-1").name.print()
info = Codecs.lookup("utf-8")
info.encode("hé").repr().print()
info.decode(b"h\\xc3\\xa9", "strict").repr().print()
info.print()
Codecs.getencoder("ascii")("a").repr().print()
Codecs.getdecoder("utf-16")(b"\\xff\\xfea\\x00").repr().print()
"""
    assert _printed(source, capsys) == (
        "utf-8\niso8859-1\n(b'h\\xc3\\xa9', 2)\n('hé', 3)\n<CodecInfo 'utf-8'>\n"
        "(b'a', 1)\n('a', 4)\n"
    )


def test_text_is_coded_in_pieces(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
e = Codecs.getincrementalencoder("utf-16")()
e.encode("a").print()
e.encode("b", True).print()
e.getstate().class_name().print()
e.reset().print()
e.setstate(0).print()
e.print()
d = Codecs.getincrementaldecoder("utf-8")("replace")
d.decode(b"\\xc3").repr().print()
d.decode(b"\\xa9", True).print()
d.reset().print()
d.print()
Codecs.iterencode(["a", "é"], "utf-8").repr().print()
Codecs.iterdecode([b"\\xc3", b"\\xa9", b"!"], "utf-8").repr().print()
Codecs.iterdecode([b"a\\xff"], "ascii", "ignore").repr().print()
"""
    assert _printed(source, capsys) == (
        "b'\\xff\\xfea\\x00'\nb'b\\x00'\nint\nNone\nNone\n<IncrementalEncoder>\n"
        "''\né\nNone\n<IncrementalDecoder>\n[b'a', b'\\xc3\\xa9']\n['é', '!']\n['a']\n"
    )


def test_only_the_four_encodings_are_taken(capsys: pytest.CaptureFixture[str]) -> None:
    for send in (
        'Codecs.encode("a", "rot13")',
        'Codecs.decode(b"a", "cp1252")',
        'Codecs.lookup("base64")',
        'Codecs.getencoder("utf-32")',
        'Codecs.getincrementaldecoder("koi8-r")',
        'Codecs.iterencode(["a"], "idna")',
    ):
        assert _caught("ValueError", send, capsys).startswith("unknown encoding ")
    assert _caught(
        "ValueError", 'Codecs.encode("a", "utf-8", "namereplace")', capsys
    ) == (
        "unknown error handler 'namereplace' — POOP handles strict, ignore and replace\n"
    )


def test_a_failure_is_worded_as_poop_s(capsys: pytest.CaptureFixture[str]) -> None:
    assert _caught("ValueError", 'Codecs.encode("é", "ascii")', capsys) == (
        "ascii cannot encode 'é' at position 0\n"
    )
    assert _caught("ValueError", 'Codecs.decode(b"\\xff")', capsys) == (
        "utf-8 cannot decode byte 0xff at position 0\n"
    )
    assert _caught(
        "ValueError",
        'Codecs.getincrementaldecoder("utf-8")().decode(b"\\xff", True)',
        capsys,
    ) == ("utf-8 cannot decode byte 0xff at position 0\n")
    assert _caught(
        "ValueError", 'Codecs.getincrementalencoder("ascii")().encode("é")', capsys
    ) == ("ascii cannot encode 'é' at position 0\n")


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Codecs.encode(5)", "#encode expects a str, got an int"),
        ('Codecs.decode("a")', "#decode expects bytes, got a str"),
        ("Codecs.lookup(5)", "#lookup"),
        ('Codecs.lookup("utf-8").encode(5)', "#encode expects a str, got an int"),
        (
            'Codecs.getincrementalencoder("utf-8")().encode("a", 1)',
            "#encode's final must be a bool, got an int",
        ),
        (
            'Codecs.getincrementaldecoder("utf-8")().decode(b"a", 1)',
            "#decode's final must be a bool, got an int",
        ),
        (
            'Codecs.getincrementalencoder("utf-8")().setstate("a")',
            "#setstate's state must be an int, got a str",
        ),
        (
            'Codecs.iterencode(5, "utf-8")',
            "#iterencode expects a collection, got an int",
        ),
        ('Codecs.lookup("utf-8").class_()()', "CodecInfo has no constructor"),
        (
            'Codecs.getincrementalencoder("utf-8")().class_()()',
            "IncrementalEncoder has no constructor",
        ),
        (
            'Codecs.getincrementaldecoder("utf-8")().class_()()',
            "IncrementalDecoder has no constructor",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)
