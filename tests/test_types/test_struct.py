import struct

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.struct_ import Struct, _StructModule


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_the_class_side_mirrors_every_name_of_the_struct_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    # `Struct` is the class itself, and `error` an attribute of it.
    functions = {name for name in vars(_StructModule) if is_message(name)}
    assert functions | {"Struct", "error"} == set(struct.__all__)
    assert Struct.error.__name__ == "error"


def test_an_instance_mirrors_every_member_of_struct_struct() -> None:
    # `format` is `object`'s `format()` builtin on every receiver (ADR 115).
    native = {name for name in dir(struct.Struct) if is_message(name)} - {"format"}
    mirrored = {name for name in vars(Struct) if is_message(name)} - {"error"}
    assert mirrored == native


def test_struct_is_named_struct(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Struct.name().print()", capsys) == "Struct\n"


def test_struct_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Struct = 1")


@pytest.mark.parametrize(
    ("send", "answer"),
    [
        ('Struct(">IH")', "Struct('>IH')"),
        ('Struct(b"<i")', "Struct('<i')"),
        ('Struct(">IH").format("")', "Struct('>IH')"),
        ('Struct(">IH").size', "6"),
        ('Struct(">IH").pack(1, 2)', r"b'\x00\x00\x00\x01\x00\x02'"),
        ('Struct(">IH").unpack(b"\\x00\\x00\\x00\\x01\\x00\\x02").repr()', "(1, 2)"),
        ('Struct("<?d").unpack(Struct("<?d").pack(True, 1.5)).repr()', "(True, 1.5)"),
        ('Struct("3s").unpack(b"abc").repr()', "(b'abc',)"),
        ('Struct.pack(">I", 7)', r"b'\x00\x00\x00\x07'"),
        ('Struct.unpack("<h", bytearray(b"\\xff\\xff")).repr()', "(-1,)"),
        ('Struct.unpack("<h", memoryview(b"\\x01\\x00")).repr()', "(1,)"),
        ('Struct.calcsize("<qd")', "16"),
        ('Struct.unpack_from("<H", b"\\x00\\x01\\x00", 1).repr()', "(1,)"),
        ('Struct("<H").unpack_from(b"\\x00\\x01\\x00", offset=1).repr()', "(1,)"),
        ('Struct.unpack_from("<H", buffer=b"\\x01\\x00").repr()', "(1,)"),
        (
            'list(Struct.iter_unpack("<H", b"\\x01\\x00\\x02\\x00")).repr()',
            "[(1,), (2,)]",
        ),
        ('Struct("<H").iter_unpack(b"\\x01\\x00").class_name()', "unpack_iterator"),
        ('Struct("<B").iter_unpack(b"\\x01\\x02").map(lambda r: r.at(0)).sum()', "3"),
        ('Struct(">I").class_name()', "Struct"),
    ],
)
def test_a_message_answers_what_struct_answers(
    send: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{answer}\n"


def test_pack_into_writes_into_a_bytearray(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "buf = bytearray(6)\n"
        'Struct.pack_into("<H", buf, 0, 1).print()\n'
        'Struct("<I").pack_into(buf, 2, 2).print()\n'
        "buf.print()"
    )
    assert _printed(source, capsys) == (
        "None\nNone\nbytearray(b'\\x01\\x00\\x02\\x00\\x00\\x00')\n"
    )


def test_pack_into_writes_into_a_writable_memoryview(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "buf = bytearray(2)\n"
        'Struct.pack_into("<H", memoryview(buf), 0, 258)\n'
        "buf.print()"
    )
    assert _printed(source, capsys) == "bytearray(b'\\x02\\x01')\n"


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            "Struct(5)",
            "TypeError: #Struct expects a format as a str or a bytes, got an int",
        ),
        (
            "Struct.pack(5)",
            "TypeError: #pack expects a format as a str or a bytes, got an int",
        ),
        (
            'Struct.unpack("<I", "abcd")',
            "TypeError: #unpack expects a buffer of bytes, got a str",
        ),
        (
            'Struct("<I").iter_unpack([1])',
            "TypeError: #iter_unpack expects a buffer of bytes, got a list",
        ),
        (
            'Struct.pack_into("<I", b"1234", 0, 1)',
            "TypeError: #pack_into writes into a bytearray or a writable memoryview, "
            "got a bytes",
        ),
        (
            'Struct.pack_into("<I", memoryview(b"1234"), 0, 1)',
            "TypeError: #pack_into writes into a bytearray or a writable memoryview, "
            "got a memoryview",
        ),
        (
            'Struct.unpack_from("<I", b"1234", "0")',
            "TypeError: #unpack_from's offset must be an int, got a str",
        ),
        (
            'Struct("<I").pack_into(bytearray(4), True, 1)',
            "TypeError: #pack_into's offset must be an int, got a bool",
        ),
        ('Struct.unpack("<I", b"x")', "error: unpack requires a buffer of 4 bytes"),
        ('Struct.calcsize("z")', "error: bad char in struct format"),
        ('Struct(">I").pack("x")', "error: required argument is not an integer"),
        ('Struct(">I").pack(1, 2)', "error: pack expected 1 items for packing (got 2)"),
    ],
)
def test_a_refusal_is_worded_for_the_message(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


def test_struct_error_is_caught_as_struct_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Try(lambda: Struct.unpack("<I", b"x")).except_(\n'
        "    Struct.error, lambda e: e.kind().print()\n"
        ").run()\n"
        'Try(lambda: Struct.calcsize("z")).except_(\n'
        "    Exception, lambda e: e.message().print()\n"
        ").run()"
    )
    assert _printed(source, capsys) == "error\nbad char in struct format\n"


def test_size_is_read_only() -> None:
    assert "AttributeError" in _refusal('Struct(">I").size = 3')


def test_calcsize_is_not_a_message_of_an_instance() -> None:
    assert "does not understand #calcsize" in _refusal('Struct(">I").calcsize("<I")')


def test_a_float_too_large_for_its_code_is_an_overflow_error() -> None:
    assert "OverflowError: float too large to pack with e format" in _refusal(
        'Struct.pack("<e", 1e300)'
    )
