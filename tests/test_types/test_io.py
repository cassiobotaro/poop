import io
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.io_ import Io

if TYPE_CHECKING:
    import pathlib

# `open`, `open_code`, `FileIO` and the buffered classes open a file by its
# name, which only `Path` does; the abstract bases, `Reader`, `Writer` and
# `IncrementalNewlineDecoder` are what a Python class builds on (ADR 159).
_LEFT_OUT = {
    "open",
    "open_code",
    "FileIO",
    "BufferedReader",
    "BufferedWriter",
    "BufferedRWPair",
    "BufferedRandom",
    "IOBase",
    "RawIOBase",
    "BufferedIOBase",
    "TextIOBase",
    "IncrementalNewlineDecoder",
    "Reader",
    "Writer",
}


@pytest.fixture(autouse=True)
def _in(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)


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


def test_io_mirrors_every_name_of_io_s_all_but_those_left_out() -> None:
    mirrored = {name for name in vars(Io) if is_message(name)}
    assert mirrored == set(io.__all__) - _LEFT_OUT


def test_io_is_named_io(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Io.name().print()", capsys) == "Io\n"


def test_io_has_no_instances() -> None:
    assert (
        "TypeError: Io has no instances — send its functions to the class, "
        "as in Io.StringIO()"
    ) in _refusal("Io()")


def test_io_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Io = 1")


@pytest.mark.parametrize(
    "name", ["SEEK_SET", "SEEK_CUR", "SEEK_END", "DEFAULT_BUFFER_SIZE"]
)
def test_a_constant_is_what_io_holds(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Io.{name}.print()", capsys) == f"{getattr(io, name)}\n"


def test_a_string_io_is_read_and_written(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
s = Io.StringIO("a\\nb\\n")
s.readline().repr().print()
s.do(lambda line: line.repr().print())
s.write("c").print()
s.getvalue().repr().print()
s.seek(0, Io.SEEK_SET).print()
s.read(1).print()
s.tell().print()
s.newlines.print()
s.line_buffering.print()
s.class_name().print()
s.print()
Io.StringIO().getvalue().repr().print()
"""
    assert _printed(source, capsys) == (
        "'a\\n'\n'b\\n'\n1\n'a\\nb\\nc'\n0\na\n1\nNone\nFalse\nStringIO\n"
        "<StringIO>\n''\n"
    )


def test_a_string_io_s_newline_is_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
u = Io.StringIO("a\\r\\nb\\rc\\n", newline=None)
u.read().repr().print()
u.newlines.repr().print()
Io.StringIO("a\\r\\n", "").read().repr().print()
Io.StringIO("x\\n", newline="\\n").newlines.print()
"""
    assert _printed(source, capsys) == (
        "'a\\nb\\nc\\n'\n('\\r', '\\n', '\\r\\n')\n'a\\r\\n'\nNone\n"
    )


def test_a_newline_seen_once_is_a_str(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
u = Io.StringIO("a\\nb\\n", newline=None)
u.read()
u.newlines.repr().print()
"""
    assert _printed(source, capsys) == "'\\n'\n"


def test_a_bytes_io_is_read_and_written(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
b = Io.BytesIO(b"xyz")
b.read(1).print()
b.read1(1).print()
b.read1().print()
b.write(b"!").print()
b.getvalue().print()
b.getbuffer().tobytes().print()
b.class_name().print()
b.print()
Io.BytesIO().getvalue().print()
Io.BytesIO(None).getvalue().print()
"""
    assert _printed(source, capsys) == (
        "b'x'\nb'y'\nb'z'\n1\nb'xyz!'\nb'xyz!'\nBytesIO\n<BytesIO>\nb''\nb''\n"
    )


def test_a_stream_in_memory_is_a_file(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
out = Io.StringIO()
With(lambda: Contextlib.redirect_stdout(out)).do(lambda _: "hi".print())
out.getvalue().repr().print()
rows = Io.StringIO()
Csv.writer(rows).writerow([1, 2])
rows.getvalue().repr().print()
With(lambda: Io.StringIO("in")).do(lambda f: f.read().print())
"""
    assert _printed(source, capsys) == "'hi\\n'\n'1,2\\r\\n'\nin\n"


def test_a_text_io_wrapper_reads_a_binary_file_as_text(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
raw = Io.BytesIO("é\\nb".encode("utf-8"))
t = Io.TextIOWrapper(raw, encoding="utf-8")
t.readline().repr().print()
t.class_name().print()
w = Io.BytesIO()
t2 = Io.TextIOWrapper(w, "utf-8", "strict", "\\n", False, True)
t2.write("ok").print()
w.getvalue().print()
Io.TextIOWrapper(Path("a.bin").open("wb"), encoding="ascii").write("z").print()
"""
    assert _printed(source, capsys) == "'é\\n'\nFile\n2\nb'ok'\n1\n"


def test_text_encoding_answers_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Io.text_encoding(None).print()
Io.text_encoding("latin-1").print()
Io.text_encoding("utf-8", 3).print()
"""
    assert _printed(source, capsys) == f"{io.text_encoding(None)}\nlatin-1\nutf-8\n"


def test_an_unsupported_operation_is_caught_as_io_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
f = Path("w.txt").open("w")
Try(lambda: f.read()).except_(Io.UnsupportedOperation, lambda e: [e.kind().print(), e.message().print()]).run()
Try(lambda: f.read()).except_(OSError, lambda e: e.message().print()).run()
f.close()
"""
    assert (
        _printed(source, capsys) == "UnsupportedOperation\nnot readable\nnot readable\n"
    )


def test_blocking_io_error_is_an_os_error(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Try(lambda: Io.BlockingIOError("busy").raise_()).except_(OSError, lambda e: e.message().print()).run()
"""
    assert _printed(source, capsys) == "busy\n"


def test_a_closed_stream_refuses_to_be_read(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
s = Io.StringIO("a")
s.close()
s.closed.print()
Try(lambda: s.read()).except_(ValueError, lambda e: e.message().print()).run()
"""
    assert _printed(source, capsys) == "True\nI/O operation on closed file\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Io.StringIO(5)", "#StringIO's initial_value must be a str, got an int"),
        ('Io.StringIO("", 5)', "#StringIO's newline must be a str, got an int"),
        ('Io.StringIO("", "x")', "illegal newline value: 'x'"),
        ('Io.BytesIO("a")', "#BytesIO expects bytes, got a str"),
        (
            "Io.TextIOWrapper(5)",
            "#TextIOWrapper expects a file opened as bytes, got an int",
        ),
        (
            "Io.TextIOWrapper(Io.StringIO())",
            "#TextIOWrapper expects a file opened as bytes, got a StringIO",
        ),
        (
            "Io.TextIOWrapper(Io.BytesIO(), encoding=5)",
            "#TextIOWrapper's encoding must be a str, got an int",
        ),
        (
            "Io.TextIOWrapper(Io.BytesIO(), line_buffering='yes')",
            "#TextIOWrapper's line_buffering must be a bool, got a str",
        ),
        ("Io.text_encoding(5)", "#text_encoding's encoding must be a str, got an int"),
        (
            'Io.text_encoding(None, "x")',
            "#text_encoding's stacklevel must be an int, got a str",
        ),
        ('Io.BytesIO().read1("x")', "#read1's size must be an int, got a str"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)


def test_seek_forgets_the_line_has_next_read_ahead(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
f = Io.StringIO("a\\nb\\n")
f.has_next().print()
f.seek(2)
f.next().repr().print()
f.has_next().print()
"""
    Interpreter().run_source(source)
    assert capsys.readouterr().out == "True\n'b\\n'\nFalse\n"


def test_readinto_fills_a_bytearray(
    capsys: pytest.CaptureFixture[str], tmp_path: pathlib.Path
) -> None:
    (tmp_path / "f").write_bytes(b"abcdef")
    Interpreter().run_source(f"""
buffer = bytearray(4)
memory = Io.BytesIO(b"hello")
"{{}} {{}}".format(memory.readinto(buffer), buffer).print()
"{{}} {{}}".format(memory.readinto1(memoryview(buffer)), buffer).print()
f = Path({str(tmp_path / "f")!r}).open("rb")
"{{}} {{}}".format(f.readinto(buffer), buffer).print()
f.close()
""")
    assert capsys.readouterr().out == (
        "4 bytearray(b'hell')\n1 bytearray(b'oell')\n4 bytearray(b'abcd')\n"
    )


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        ('Io.StringIO("a").readinto(bytearray(1))', "open the file in binary mode"),
        ('Io.BytesIO(b"a").readinto(b"x")', "#readinto writes to a bytearray"),
    ],
)
def test_readinto_refuses_what_it_cannot_fill(source: str, refusal: str) -> None:
    with pytest.raises(ExecutionError, match=refusal):
        Interpreter().run_source(source)


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            'Io.StringIO("a").peek()',
            "AttributeError: StringIO does not understand #peek — Python's file "
            "of this kind does not answer it",
        ),
        (
            "Io.TextIOWrapper(Io.BytesIO()).reconfigure(encoding=5)",
            "TypeError: #reconfigure's encoding must be a str, got an int",
        ),
        (
            'Io.TextIOWrapper(Io.BytesIO()).reconfigure(write_through="x")',
            "TypeError: #reconfigure's write_through must be a bool, got a str",
        ),
        (
            'Io.BytesIO(b"a").read1("x")',
            "TypeError: #read1's size must be an int, got a str",
        ),
    ],
)
def test_a_file_refuses_what_its_kind_does_not_answer(
    source: str, refusal: str
) -> None:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    assert refusal in str(exc_info.value)


def test_a_detached_file_prints(capsys: pytest.CaptureFixture[str]) -> None:
    source = "f = Io.TextIOWrapper(Io.BytesIO())\nf.detach()\nf.print()"
    assert _printed(source, capsys) == "<File name='' mode=''>\n"


def test_a_file_opened_by_its_descriptor_is_named_by_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "ends = Os.pipe()\n"
        'With(lambda: Os.fdopen(ends.at(0), "rb")).do(\n'
        "    lambda f: (f.name == ends.at(0)).print()\n"
        ")\n"
        "Os.close(ends.at(1))\n"
        "Io.BytesIO().print()\n"
    )
    assert _printed(source, capsys) == "True\n<BytesIO>\n"


@pytest.mark.parametrize("name", ["name", "mode", "encoding"])
def test_bytes_kept_in_memory_have_no_name_mode_or_encoding(name: str) -> None:
    assert f"BytesIO does not understand #{name}" in _refusal(f"Io.BytesIO().{name}")
