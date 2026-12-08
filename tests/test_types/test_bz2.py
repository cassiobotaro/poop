import bz2
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.bz2_ import Bz2

if TYPE_CHECKING:
    import pathlib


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


def test_bz2_mirrors_every_name_of_bz2_s_all() -> None:
    # `BZ2File` is left out: `open` answers its instances as a `File`.
    mirrored = {name for name in vars(Bz2) if is_message(name)}
    assert mirrored == set(bz2.__all__) - {"BZ2File"}


def test_bz2_is_named_bz2(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Bz2.name().print()", capsys) == "Bz2\n"


def test_bz2_has_no_instances() -> None:
    assert (
        "TypeError: Bz2 has no instances — send its functions to the "
        'class, as in Bz2.compress(b"data")'
    ) in _refusal("Bz2()")


def test_bz2_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Bz2 = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Bz2.decompress(Bz2.compress(b"hello"))', "b'hello'"),
        ('Bz2.decompress(Bz2.compress(bytearray(b"hi"), 1))', "b'hi'"),
        ('Bz2.compress(b"hello").slice(0, 3)', "b'BZh'"),
        ('Bz2.compress(b"").class_name()', "bytes"),
        ('Bz2.decompress(Bz2.compress(b"a") + Bz2.compress(b"b"))', "b'ab'"),
    ],
)
def test_a_function_answers_what_bz2_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_a_compressor_is_fed_one_piece_at_a_time(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
c = Bz2.BZ2Compressor(5)
data = c.compress(b"one ") + c.compress(b"two") + c.flush()
d = Bz2.BZ2Decompressor()
d.needs_input.print()
d.decompress(data + b"tail", 3).print()
d.decompress(b"").print()
d.eof.print()
d.unused_data.print()
c.class_name().print()
"""
    assert _printed(source, capsys) == (
        "True\nb'one'\nb' two'\nTrue\nb'tail'\nBZ2Compressor\n"
    )


def test_open_writes_and_reads_text(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "notes.txt.bz2"
    source = f"""
p = Path({str(target)!r})
With(lambda: Bz2.open(p, "wt", encoding="utf-8")).do(lambda f: f.write("one\\ntwo\\n"))
With(lambda: Bz2.open(p, "rt")).do(lambda f: f.do(lambda line: line.strip().print()))
"""
    assert _printed(source, capsys) == "one\ntwo\n"
    assert bz2.decompress(target.read_bytes()) == b"one\ntwo\n"


def test_open_reads_bytes_from_a_name_or_a_file(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "data.bz2"
    target.write_bytes(bz2.compress(b"payload"))
    source = f"""
f = Bz2.open({str(target)!r})
f.class_name().print()
f.read().print()
f.close()
raw = Path({str(target)!r}).open("rb")
With(lambda: Bz2.open(raw)).do(lambda g: g.read(3).print())
raw.close()
"""
    assert _printed(source, capsys) == "File\nb'payload'\nb'pay'\n"


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        ("OSError", 'Bz2.decompress(b"hello")', "Invalid data stream"),
        (
            "ValueError",
            'Bz2.decompress(Bz2.compress(b"hello").slice(0, 20))',
            "Compressed data ended before the end-of-stream marker was reached",
        ),
        (
            "ValueError",
            'Bz2.compress(b"x", 10)',
            "compresslevel must be between 1 and 9",
        ),
        ("ValueError", "Bz2.BZ2Compressor(0)", "compresslevel must be between 1 and 9"),
        ("ValueError", 'Bz2.open("x.bz2", "q")', "Invalid mode: 'q'"),
        (
            "ValueError",
            'Bz2.open("x.bz2", "rb", encoding="utf-8")',
            "Argument 'encoding' not supported in binary mode",
        ),
        (
            "FileNotFoundError",
            'Bz2.open("/no/such/dir/x.bz2")',
            "No such file or directory: '/no/such/dir/x.bz2'",
        ),
    ],
)
def test_a_failure_is_raised_as_its_mirror(
    kind: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, send, capsys) == f"{sentence}\n"


def test_a_finished_decompressor_refuses_more(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
d = Bz2.BZ2Decompressor()
d.decompress(Bz2.compress(b"x"))
Try(lambda: d.decompress(b"x")).except_(EOFError, lambda e: e.message().print()).run()
c = Bz2.BZ2Compressor()
c.flush()
Try(lambda: c.compress(b"x")).except_(ValueError, lambda e: e.message().print()).run()
"""
    assert _printed(source, capsys) == (
        "End of stream already reached\nCompressor has been flushed\n"
    )


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ('Bz2.compress("x")', "#compress expects bytes, got a str"),
        (
            'Bz2.compress(b"x", "9")',
            "#compress's compresslevel must be an int, got a str",
        ),
        ("Bz2.decompress(None)", "#decompress expects bytes, got a NoneType"),
        ("Bz2.open(5)", "#open expects a str, a path or a file, got an int"),
        ('Bz2.open("x", 5)', "#open's mode must be a str, got an int"),
        (
            'Bz2.open("x", "rt", encoding=5)',
            "#open's encoding must be a str, got an int",
        ),
        (
            'Bz2.BZ2Compressor("9")',
            "#BZ2Compressor's compresslevel must be an int, got a str",
        ),
        ("Bz2.BZ2Compressor().compress(1)", "#compress expects bytes, got an int"),
        (
            'Bz2.BZ2Decompressor().decompress(b"", "1")',
            "#decompress's max_length must be an int, got a str",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert f"TypeError: {message}" in _refusal(send)
