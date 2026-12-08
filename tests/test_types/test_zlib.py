import zlib

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.zlib_ import Zlib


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


def test_zlib_mirrors_every_name_of_the_zlib_module() -> None:
    # `zlib` has no `__all__`: its public names are the ones it exports.
    # A later Python's new name fails here rather than going unmirrored.
    mirrored = {name for name in vars(Zlib) if is_message(name)}
    assert mirrored == {name for name in vars(zlib) if is_message(name)}


def test_zlib_is_named_zlib(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Zlib.name().print()", capsys) == "Zlib\n"


def test_zlib_has_no_instances() -> None:
    assert (
        "TypeError: Zlib has no instances — send its functions to the "
        'class, as in Zlib.compress(b"data")'
    ) in _refusal("Zlib()")


def test_zlib_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Zlib = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Zlib.MAX_WBITS", str(zlib.MAX_WBITS)),
        ("Zlib.Z_BEST_COMPRESSION", str(zlib.Z_BEST_COMPRESSION)),
        ("Zlib.DEFLATED.class_name()", "int"),
        ("Zlib.ZLIB_VERSION", zlib.ZLIB_VERSION),
        ("Zlib.ZLIB_RUNTIME_VERSION.class_name()", "str"),
    ],
)
def test_constants_are_attributes(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Zlib.decompress(Zlib.compress(b"hello hello"))', "b'hello hello'"),
        ('Zlib.decompress(Zlib.compress(b"hi", 9))', "b'hi'"),
        ('Zlib.decompress(Zlib.compress(b"hi", level=0, wbits=31), 31)', "b'hi'"),
        ('Zlib.decompress(Zlib.compress(bytearray(b"hi")), bufsize=1)', "b'hi'"),
        ('Zlib.compress(b"").class_name()', "bytes"),
        ('Zlib.crc32(b"hello")', str(zlib.crc32(b"hello"))),
        ('Zlib.crc32(b"lo", Zlib.crc32(b"hel"))', str(zlib.crc32(b"hello"))),
        ('Zlib.adler32(b"hello")', str(zlib.adler32(b"hello"))),
        ('Zlib.adler32(b"lo", Zlib.adler32(b"hel"))', str(zlib.adler32(b"hello"))),
        (
            'Zlib.crc32_combine(Zlib.crc32(b"hel"), Zlib.crc32(b"lo"), 2)',
            str(zlib.crc32(b"hello")),
        ),
        (
            'Zlib.adler32_combine(Zlib.adler32(b"hel"), Zlib.adler32(b"lo"), 2)',
            str(zlib.adler32(b"hello")),
        ),
    ],
)
def test_a_function_answers_what_zlib_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_a_stream_compresses_piece_by_piece(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
c = Zlib.compressobj(9, zdict=b"hello")
c.copy().flush(Zlib.Z_SYNC_FLUSH)
data = c.compress(b"hello ") + c.compress(b"hello ") + c.compress(b"world") + c.flush()
d = Zlib.decompressobj(zdict=b"hello")
d.eof.print()
d.decompress(data + b"tail", 4).print()
d.unconsumed_tail.class_name().print()
d.copy().decompress(d.unconsumed_tail).print()
d.flush().print()
"""
    out = _printed(source, capsys).splitlines()
    assert out[0] == "False"
    assert out[1] == "b'hell'"
    assert out[2] == "bytes"
    assert out[3] == "b'o hello world'"
    assert out[4] == "b'o hello world'"


def test_a_finished_stream_keeps_what_follows_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
d = Zlib.decompressobj()
d.decompress(Zlib.compress(b"ab") + b"rest").print()
d.eof.print()
d.unused_data.print()
d.flush(1).print()
"""
    assert _printed(source, capsys) == "b'ab'\nTrue\nb'rest'\nb''\n"


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        (
            "Zlib.error",
            'Zlib.decompress(b"xx")',
            "Error -3 while decompressing data: incorrect header check",
        ),
        ("Exception", 'Zlib.compress(b"x", 42)', "Bad compression level"),
        ("ValueError", 'Zlib.decompress(b"x", 15, -1)', "bufsize cannot be negative"),
        (
            "ValueError",
            "Zlib.decompressobj().flush(0)",
            "length must be greater than zero",
        ),
        (
            "OverflowError",
            'Zlib.compress(b"x", 2 ** 70)',
            "Python int too large to convert to C int",
        ),
    ],
)
def test_a_failure_is_raised_as_its_mirror(
    kind: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, send, capsys) == f"{sentence}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ('Zlib.compress("text")', "#compress expects bytes, got a str"),
        ("Zlib.crc32(1)", "#crc32 expects bytes, got an int"),
        ('Zlib.compress(b"x", "9")', "#compress's level must be an int, got a str"),
        ('Zlib.compressobj(zdict="x")', "#compressobj expects bytes, got a str"),
        (
            "Zlib.decompressobj(1.5)",
            "#decompressobj's wbits must be an int, got a float",
        ),
        ('Zlib.compressobj().compress("x")', "#compress expects bytes, got a str"),
        (
            'Zlib.decompressobj().decompress(b"", "1")',
            "#decompress's max_length must be an int, got a str",
        ),
        (
            "Zlib.crc32_combine(1, 2, None)",
            "#crc32_combine's len2 must be an int, got a NoneType",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("TypeError", send, capsys) == f"{sentence}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Compress()", "Compress has no constructor"),
        ("Decompress()", "Decompress has no constructor"),
    ],
)
def test_the_stream_objects_have_no_constructor(send: str, sentence: str) -> None:
    source = f"{send.split('(', maxsplit=1)[0]} = Zlib.{'compressobj' if send[0] == 'C' else 'decompressobj'}().class_()\n{send}"
    assert sentence in _refusal(source)


def test_the_stream_objects_are_named_after_python_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "Zlib.compressobj().class_name().print()\nZlib.decompressobj().class_name().print()"
    assert _printed(source, capsys) == "Compress\nDecompress\n"


def test_an_attribute_of_decompress_cannot_be_assigned() -> None:
    assert "AttributeError: Decompress computes #eof — it cannot be assigned" in (
        _refusal("d = Zlib.decompressobj()\nd.eof = True")
    )
