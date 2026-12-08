import lzma
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.lzma_ import Lzma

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


def test_lzma_mirrors_every_name_of_lzma_s_all() -> None:
    # `LZMAFile` is left out: `open` answers its instances as a `File`.
    mirrored = {name for name in vars(Lzma) if is_message(name)}
    assert mirrored == set(lzma.__all__) - {"LZMAFile"}


def test_lzma_is_named_lzma(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Lzma.name().print()", capsys) == "Lzma\n"


def test_lzma_has_no_instances() -> None:
    assert (
        "TypeError: Lzma has no instances — send its functions to the "
        'class, as in Lzma.compress(b"data")'
    ) in _refusal("Lzma()")


def test_lzma_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Lzma = 1")


@pytest.mark.parametrize(
    "name",
    [n for n in lzma.__all__ if n.isupper() or n.startswith(("CHECK", "FILTER"))],
)
def test_a_constant_is_what_lzma_holds(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Lzma.{name}.print()", capsys) == f"{getattr(lzma, name)}\n"


_RAW = '[{"id": Lzma.FILTER_LZMA2, "preset": 6}]'


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Lzma.decompress(Lzma.compress(b"hello"))', "b'hello'"),
        ('Lzma.compress(b"hello").slice(0, 6)', "b'\\xfd7zXZ\\x00'"),
        ('Lzma.decompress(Lzma.compress(b"hi", Lzma.FORMAT_ALONE))', "b'hi'"),
        (
            'Lzma.decompress(Lzma.compress(b"hi", check=Lzma.CHECK_NONE, preset=1))',
            "b'hi'",
        ),
        (
            f'Lzma.decompress(Lzma.compress(b"raw", Lzma.FORMAT_RAW, filters={_RAW}), '
            f"Lzma.FORMAT_RAW, filters={_RAW})",
            "b'raw'",
        ),
        ('Lzma.decompress(Lzma.compress(bytearray(b"x")), memlimit=None)', "b'x'"),
        ("Lzma.is_check_supported(Lzma.CHECK_CRC64)", "True"),
        ("Lzma.is_check_supported(Lzma.CHECK_ID_MAX)", "False"),
    ],
)
def test_a_function_answers_what_lzma_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_a_compressor_is_fed_one_piece_at_a_time(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
c = Lzma.LZMACompressor(check=Lzma.CHECK_SHA256)
data = c.compress(b"one ") + c.compress(b"two") + c.flush()
d = Lzma.LZMADecompressor()
d.needs_input.print()
d.decompress(data + b"tail").print()
d.check.print()
d.eof.print()
d.unused_data.print()
r = Lzma.LZMADecompressor(Lzma.FORMAT_XZ, 1 << 24)
r.decompress(data, 3).print()
"""
    assert _printed(source, capsys) == ("True\nb'one two'\n10\nTrue\nb'tail'\nb'one'\n")


def test_open_writes_and_reads_text(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "notes.txt.xz"
    source = f"""
p = Path({str(target)!r})
With(lambda: Lzma.open(p, "wt", preset=9, encoding="utf-8")).do(lambda f: f.write("one\\ntwo\\n"))
With(lambda: Lzma.open(p, "rt")).do(lambda f: f.do(lambda line: line.strip().print()))
raw = Path({str(target)!r}).open("rb")
With(lambda: Lzma.open(raw, format=Lzma.FORMAT_XZ)).do(lambda g: g.read(3).print())
raw.close()
"""
    assert _printed(source, capsys) == "one\ntwo\nb'one'\n"
    assert lzma.decompress(target.read_bytes()) == b"one\ntwo\n"


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        (
            "Lzma.LZMAError",
            'Lzma.decompress(b"nope!nope!nope!")',
            "Input format not supported by decoder",
        ),
        (
            "Exception",
            'Lzma.compress(b"x", filters=[{"id": 5}])',
            "Invalid or unsupported options",
        ),
        (
            "ValueError",
            'Lzma.compress(b"x", Lzma.FORMAT_RAW)',
            "Must specify filters for FORMAT_RAW",
        ),
        ("ValueError", 'Lzma.open("x.xz", "q")', "Invalid mode: 'q'"),
        (
            "ValueError",
            'Lzma.open("x.xz", "rb", encoding="utf-8")',
            "Argument 'encoding' not supported in binary mode",
        ),
        (
            "FileNotFoundError",
            'Lzma.open("/no/such/dir/x.xz")',
            "No such file or directory: '/no/such/dir/x.xz'",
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
d = Lzma.LZMADecompressor()
d.decompress(Lzma.compress(b"x"))
Try(lambda: d.decompress(b"x")).except_(EOFError, lambda e: e.message().print()).run()
"""
    assert _printed(source, capsys) == "Already at end of stream\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ('Lzma.compress("x")', "#compress expects bytes, got a str"),
        ('Lzma.compress(b"x", "1")', "#compress's format must be an int, got a str"),
        (
            'Lzma.compress(b"x", preset="9")',
            "#compress's preset must be an int, got a str",
        ),
        (
            'Lzma.compress(b"x", filters=5)',
            "#compress expects a collection, got an int",
        ),
        (
            'Lzma.compress(b"x", filters=[5])',
            "#compress's filters must hold dicts, got an int",
        ),
        (
            'Lzma.compress(b"x", filters=[{1: 5}])',
            "#compress's filter keys must be strs, got an int",
        ),
        (
            'Lzma.compress(b"x", filters=[{"id": "a"}])',
            "#compress's id must be an int, got a str",
        ),
        (
            'Lzma.decompress(b"x", memlimit="1")',
            "#decompress's memlimit must be an int, got a str",
        ),
        (
            'Lzma.is_check_supported("x")',
            "#is_check_supported's check_id must be an int, got a str",
        ),
        ("Lzma.open(5)", "#open expects a str, a path or a file, got an int"),
        ('Lzma.open("x", format="a")', "#open's format must be an int, got a str"),
        (
            'Lzma.LZMACompressor(check="a")',
            "#LZMACompressor's check must be an int, got a str",
        ),
        (
            'Lzma.LZMADecompressor("a")',
            "#LZMADecompressor's format must be an int, got a str",
        ),
        ("Lzma.LZMACompressor().compress(1)", "#compress expects bytes, got an int"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert f"TypeError: {message}" in _refusal(send)
