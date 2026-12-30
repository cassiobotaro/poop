import mmap as _mmap
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.exceptions import PoopExcMeta
from poop.types.mmap_ import Mmap, mmap

if TYPE_CHECKING:
    from pathlib import Path


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


@pytest.fixture
def data(tmp_path: Path) -> str:
    path = tmp_path / "data.bin"
    path.write_bytes(b"hello world\nsecond\n")
    return str(path)


def test_mmap_holds_the_map_the_modes_and_the_sizes() -> None:
    mirrored = {name for name in vars(Mmap) if is_message(name)}
    assert mirrored == {
        "mmap",
        "error",
        "ACCESS_DEFAULT",
        "ACCESS_READ",
        "ACCESS_WRITE",
        "ACCESS_COPY",
        "PAGESIZE",
        "ALLOCATIONGRANULARITY",
    }


def test_a_map_answers_every_portable_message_of_python_s() -> None:
    unix_only = {"madvise", "set_name"}
    python = {n for n in dir(_mmap.mmap) if not n.startswith("_")} - unix_only
    poop = {n for n in vars(mmap) if is_message(n)} - {"len", "at", "at_put", "slice"}
    assert poop == python


def test_mmap_is_named_mmap(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Mmap.name().print()
Mmap.mmap(-1, 4).class_name().print()
"""
    assert _printed(source, capsys) == "Mmap\nmmap\n"


def test_mmap_has_no_instances() -> None:
    assert (
        "TypeError: Mmap has no instances — map a file opened as bytes, "
        'as in Mmap.mmap(Path("data.bin").open("r+b"), 0)'
    ) in _refusal("Mmap()")


def test_mmap_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Mmap = 1")


def test_the_constants_are_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Mmap.ACCESS_DEFAULT.print()
Mmap.ACCESS_READ.print()
Mmap.ACCESS_WRITE.print()
Mmap.ACCESS_COPY.print()
Mmap.PAGESIZE.print()
Mmap.ALLOCATIONGRANULARITY.print()
Mmap.error.name().print()
"""
    values = [
        _mmap.ACCESS_DEFAULT,
        _mmap.ACCESS_READ,
        _mmap.ACCESS_WRITE,
        _mmap.ACCESS_COPY,
        _mmap.PAGESIZE,
        _mmap.ALLOCATIONGRANULARITY,
    ]
    assert _printed(source, capsys) == "".join(f"{v}\n" for v in values) + "OSError\n"


def test_a_file_is_read_through_its_map(
    data: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
f = Path({data!r}).open("r+b")
m = Mmap.mmap(f, 0)
m.len().print()
m.size().print()
m.readline().print()
m.read(3).print()
m.tell().print()
m.read_byte().print()
m.at(0).print()
m.at(-1).print()
m.slice(0, 5).print()
m.find(b"world", 0).print()
m.rfind(b"o", 0).print()
m.seek(0).print()
m.read().print()
m.close()
m.closed.print()
f.close()
"""
    assert _printed(source, capsys) == (
        "19\n19\nb'hello world\\n'\nb'sec'\n15\n111\n104\n10\nb'hello'\n6\n15\n"
        "0\nb'hello world\\nsecond\\n'\nTrue\n"
    )


def test_a_write_reaches_the_file(
    data: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
f = Path({data!r}).open("r+b")
m = Mmap.mmap(f, 0)
m.at_put(0, 72).class_name().print()
m.seek(6)
m.write(b"W").print()
m.write_byte(79)
m.move(12, 0, 5)
m.flush()
m.close()
f.close()
Path({data!r}).read_bytes().print()
"""
    assert _printed(source, capsys) == "mmap\n1\nb'Hello WOrld\\nHellod\\n'\n"


def test_memory_no_file_backs(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
a = Mmap.mmap(-1, 4)
a.write(b"ab")
a.slice(None).print()
a.len().print()
a.seekable().print()
a.print()
a.close()
a.print()
"""
    assert _printed(source, capsys) == (
        "b'ab\\x00\\x00'\n4\nTrue\n<mmap length=4>\n<mmap closed>\n"
    )


def test_a_file_s_map_is_resized_with_the_file(
    data: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
f = Path({data!r}).open("r+b")
m = Mmap.mmap(f, 0)
m.resize(5)
m.len().print()
m.close()
f.close()
Path({data!r}).read_bytes().print()
"""
    assert _printed(source, capsys) == "5\nb'hello'\n"


def test_with_closes_the_map(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
m = Mmap.mmap(-1, 2)
With(lambda: m).do(lambda it: it.size().print())
m.closed.print()
With(lambda: m).do(lambda it: it.size())
"""
    with pytest.raises(ExecutionError, match="ValueError: mmap closed or invalid"):
        _printed(source, capsys)
    assert capsys.readouterr().out == "2\nTrue\n"


def test_a_read_only_map_refuses_a_write(
    data: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
r = Mmap.mmap(Path({data!r}).open("rb"), 0, access=Mmap.ACCESS_READ)
r.read(5).print()
Try(lambda: r.write(b"x")).except_(TypeError, lambda e: "refused".print()).run()
"""
    assert _printed(source, capsys) == "b'hello'\nrefused\n"


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ("Mmap.mmap(-1, 4).at(9)", "IndexError: mmap has no element at 9"),
        ("Mmap.mmap(-1, 4).at_put(9, 1)", "IndexError: mmap has no element at 9"),
        ('Mmap.mmap(-1, 4).at("x")', "TypeError: mmap.at expects an int index"),
        ("m = Mmap.mmap(-1, 4)\nm.close()\nm.read()", "ValueError: mmap closed"),
        (
            'Mmap.mmap("data.bin", 4)',
            "TypeError: #mmap's file must be a descriptor, a file opened as "
            "bytes, or -1 for memory no file backs, got a str",
        ),
        (
            'Mmap.mmap(-1, "4")',
            "TypeError: #mmap's length must be an int, got a str",
        ),
        ('Mmap.mmap(-1, 4).write("x")', "TypeError: #write expects bytes, got a str"),
        (
            'Mmap.mmap(-1, 4).at_put(0, "x")',
            "TypeError: #at_put's byte must be an int, got a str",
        ),
    ],
)
def test_wrong_kinds_are_refused_in_poop_s_words(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


def test_an_empty_file_is_refused(tmp_path: Path) -> None:
    empty = tmp_path / "empty.bin"
    empty.write_bytes(b"")
    assert "ValueError: cannot mmap an empty file" in _refusal(
        f"Mmap.mmap(Path({str(empty)!r}).open('r+b'), 0)"
    )


def test_a_file_opened_as_text_is_refused(data: str) -> None:
    assert "got a File" in _refusal(f"Mmap.mmap(Path({data!r}).open(), 0)")


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            "Mmap.mmap(-1, 4).write_byte(300)",
            "OverflowError: unsigned byte integer is greater than maximum",
        ),
        ("Mmap.mmap(-1, 4).seek(2**70)", "OverflowError: Python int too large"),
        ("Mmap.mmap(-1, 2**70)", "OverflowError: Python int too large"),
        (
            "f = Path({data!r}).open('r+b')\nf.close()\nMmap.mmap(f, 0)",
            "ValueError: I/O operation on closed file",
        ),
    ],
)
def test_a_native_failure_is_raised_as_its_mirror(
    data: str, source: str, sentence: str
) -> None:
    # The sentence is Python's, which names no construct POOP forbids (ADR
    # 38); the class is the mirror `except_` catches, never the native.
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source.format(data=data))
    assert sentence in str(exc_info.value)
    assert isinstance(type(exc_info.value.__cause__), PoopExcMeta)
