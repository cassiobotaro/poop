import gzip
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.gzip_ import Gzip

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


def test_gzip_mirrors_every_name_of_gzip_s_all() -> None:
    # `GzipFile` is left out: `open` answers its instances as a `File`.
    mirrored = {name for name in vars(Gzip) if is_message(name)}
    assert mirrored == set(gzip.__all__) - {"GzipFile"}


def test_gzip_is_named_gzip(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Gzip.name().print()", capsys) == "Gzip\n"


def test_gzip_has_no_instances() -> None:
    assert (
        "TypeError: Gzip has no instances — send its functions to the "
        'class, as in Gzip.compress(b"data")'
    ) in _refusal("Gzip()")


def test_gzip_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Gzip = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Gzip.decompress(Gzip.compress(b"hello"))', "b'hello'"),
        ('Gzip.decompress(Gzip.compress(bytearray(b"hi"), 9))', "b'hi'"),
        ('Gzip.compress(b"x", mtime=0) == Gzip.compress(b"x")', "True"),
        ('Gzip.decompress(Gzip.compress(b"x", mtime=None))', "b'x'"),
        ('Gzip.compress(b"").class_name()', "bytes"),
        ('Gzip.compress(b"hello", 0).slice(0, 2)', "b'\\x1f\\x8b'"),
    ],
)
def test_a_function_answers_what_gzip_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_open_writes_and_reads_text(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "notes.txt.gz"
    source = f"""
p = Path({str(target)!r})
With(lambda: Gzip.open(p, "wt", encoding="utf-8")).do(lambda f: f.write("one\\ntwo\\n"))
With(lambda: Gzip.open(p, "rt")).do(lambda f: f.do(lambda line: line.strip().print()))
"""
    assert _printed(source, capsys) == "one\ntwo\n"
    assert gzip.decompress(target.read_bytes()) == b"one\ntwo\n"


def test_open_reads_bytes_from_a_name(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "data.gz"
    target.write_bytes(gzip.compress(b"payload"))
    source = f"""
f = Gzip.open({str(target)!r})
f.class_name().print()
f.read().print()
f.close()
f.closed.print()
"""
    assert _printed(source, capsys) == "File\nb'payload'\nTrue\n"


def test_open_wraps_an_open_file(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "data.gz"
    target.write_bytes(gzip.compress(b"payload"))
    source = f"""
raw = Path({str(target)!r}).open("rb")
With(lambda: Gzip.open(raw)).do(lambda f: f.read(3).print())
"""
    assert _printed(source, capsys) == "b'pay'\n"


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        ("Gzip.BadGzipFile", 'Gzip.decompress(b"hello")', "Not a gzipped file (b'he')"),
        ("OSError", 'Gzip.decompress(b"hello")', "Not a gzipped file (b'he')"),
        (
            "EOFError",
            'Gzip.decompress(Gzip.compress(b"hello").slice(0, 15))',
            "Compressed file ended before the end-of-stream marker was reached",
        ),
        (
            "Zlib.error",
            'Gzip.decompress(b"\\x1f\\x8b\\x08\\x00\\x00\\x00\\x00\\x00\\x00\\x03garbage")',
            "Error -3 while decompressing data: invalid block type",
        ),
        (
            "ValueError",
            'Gzip.open("x.gz", "rb", encoding="utf-8")',
            "Argument 'encoding' not supported in binary mode",
        ),
        (
            "FileNotFoundError",
            'Gzip.open("/no/such/dir/x.gz")',
            "No such file or directory: '/no/such/dir/x.gz'",
        ),
    ],
)
def test_a_failure_is_raised_as_its_mirror(
    kind: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, send, capsys) == f"{sentence}\n"


def test_a_bad_file_fails_when_it_is_read(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "bad.gz"
    target.write_bytes(b"not gzip at all")
    send = f"Gzip.open({str(target)!r}).read()"
    assert _caught("Gzip.BadGzipFile", send, capsys) == ("Not a gzipped file (b'no')\n")


def test_bad_gzip_file_is_an_os_error(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "Gzip.BadGzipFile.name().print()\nGzip.BadGzipFile.is_subclass(OSError).print()"
    )
    assert _printed(source, capsys) == "BadGzipFile\nTrue\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ('Gzip.compress("text")', "#compress expects bytes, got a str"),
        ('Gzip.decompress("text")', "#decompress expects bytes, got a str"),
        (
            'Gzip.compress(b"x", "9")',
            "#compress's compresslevel must be an int, got a str",
        ),
        (
            'Gzip.compress(b"x", mtime="0")',
            "#compress expects a real number, got a str",
        ),
        ("Gzip.open(1)", "#open expects a str, a path or a file, got an int"),
        ('Gzip.open("x.gz", 1)', "#open's mode must be a str, got an int"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("TypeError", send, capsys) == f"{sentence}\n"


def test_a_time_with_a_fraction_is_written_in_seconds(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # `Time.time()` is a float, and `gzip` keeps its whole seconds.
    Interpreter().run_source(
        'Gzip.compress(b"a", mtime=7.9).print()\nGzip.compress(b"a", mtime=7).print()'
    )
    one, other = capsys.readouterr().out.splitlines()
    assert one == other
