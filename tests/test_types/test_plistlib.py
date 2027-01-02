import plistlib
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.plistlib_ import Plistlib

if TYPE_CHECKING:
    import pathlib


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


def test_plistlib_mirrors_every_name_of_plistlib_s_all() -> None:
    mirrored = {name for name in vars(Plistlib) if is_message(name)}
    assert mirrored == set(plistlib.__all__)


def test_plistlib_is_named_plistlib(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Plistlib.name().print()", capsys) == "Plistlib\n"


def test_plistlib_has_no_instances() -> None:
    assert (
        "TypeError: Plistlib has no instances — send its functions to the "
        "class, as in Plistlib.loads(data)"
    ) in _refusal("Plistlib()")


def test_plistlib_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Plistlib = 1")


def test_a_property_list_round_trips(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
data = Plistlib.dumps({"name": "poop", "n": [1, 2.5, True], "t": (1,), "raw": b"\\x00", "when": DateTime(2026, 12, 8, 10, 0)})
data.class_name().print()
data.startswith(b"<?xml").print()
back = Plistlib.loads(data)
back.repr().print()
back.at("when").class_name().print()
Plistlib.loads(data.decode("utf-8")).at("name").print()
Plistlib.loads(bytearray(data)).at("t").print()
"""
    assert _printed(source, capsys) == (
        "bytes\nTrue\n{'n': [1, 2.5, True], 'name': 'poop', 'raw': b'\\x00', "
        "'t': [1], 'when': DateTime(2026, 12, 8, 10, 0)}\nDateTime\npoop\n1\n"
    )


def test_the_binary_format_is_read_and_written(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
b = Plistlib.dumps({"r": Plistlib.UID(3), "a": 1}, fmt=Plistlib.FMT_BINARY, sort_keys=False)
b.startswith(b"bplist00").print()
back = Plistlib.loads(b, fmt=Plistlib.FMT_BINARY)
back.at("r").data.print()
(back.at("r") == Plistlib.UID(3)).print()
back.keys().repr().print()
Plistlib.loads(b).at("a").print()
"""
    assert _printed(source, capsys) == ("True\n3\nTrue\ndict_keys(['r', 'a'])\n1\n")


def test_a_file_is_read_and_written(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
With(lambda: Path("a.plist").open("wb")).do(lambda f: Plistlib.dump({"b": 2, "a": 1}, f, skipkeys=True).print())
With(lambda: Path("a.plist").open("rb")).do(lambda f: Plistlib.load(f).keys().repr().print())
out = Io.BytesIO()
Plistlib.dump([DateTime(2026, 1, 1, tzinfo=TimeZone.utc)], out, fmt=Plistlib.FMT_BINARY, aware_datetime=True)
out.seek(0)
Plistlib.load(out, aware_datetime=True).at(0).tzinfo.print()
"""
    assert _printed(source, capsys) == "None\ndict_keys(['a', 'b'])\nUTC\n"


def test_a_uid_and_a_format_answer_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
u = Plistlib.UID(7)
u.print()
u.data.print()
(u == Plistlib.UID(8)).print()
{u: 1}.at(Plistlib.UID(7)).print()
Plistlib.FMT_XML.print()
Plistlib.FMT_BINARY.value.print()
(Plistlib.FMT_XML == Plistlib.FMT_XML).print()
"""
    assert _printed(source, capsys) == (
        "UID(7)\n7\nFalse\n1\nPlistFormat.FMT_XML\n2\nTrue\n"
    )


def test_plistlib_s_failures_keep_their_sentences(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _caught(
        "Plistlib.InvalidFileException", 'Plistlib.loads(b"nope")', capsys
    ) == ("Invalid file\n")
    assert _caught("ValueError", 'Plistlib.loads(b"nope")', capsys) == "Invalid file\n"
    assert _caught("TypeError", "Plistlib.dumps({1, 2})", capsys) == (
        "unsupported type: set\n"
    )
    assert _caught("TypeError", "Plistlib.dumps(Plistlib.UID(1))", capsys) == (
        "unsupported type: UID\n"
    )
    assert _caught("TypeError", "Plistlib.dumps({1: 2})", capsys) == (
        "keys must be strings\n"
    )
    assert (
        _caught("ValueError", "Plistlib.UID(-1)", capsys) == "UIDs must be positive\n"
    )
    assert _caught(
        "OverflowError", "Plistlib.dumps(2 ** 70, fmt=Plistlib.FMT_BINARY)", capsys
    ) == ("1180591620717411303424\n")


def test_a_closed_file_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
f = Io.BytesIO()
f.close()
Try(lambda: Plistlib.dump({}, f)).except_(ValueError, lambda e: e.message().print()).run()
"""
    assert _printed(source, capsys).startswith("I/O operation on closed file")


def test_a_missing_file_is_os_s_failure(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
f = Path("x.plist").open("wb")
Try(lambda: Plistlib.load(f)).except_(OSError, lambda e: e.message().print()).run()
"""
    assert _printed(source, capsys) == "read\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Plistlib.loads(5)", "#loads expects bytes or a str, got an int"),
        (
            "Plistlib.loads(b'', fmt=1)",
            "#loads's fmt must be Plistlib.FMT_XML or Plistlib.FMT_BINARY, got an int",
        ),
        (
            "Plistlib.dumps({}, fmt=None)",
            "#dumps's fmt must be Plistlib.FMT_XML or Plistlib.FMT_BINARY, got a NoneType",
        ),
        (
            "Plistlib.dumps({}, sort_keys='yes')",
            "#dumps's sort_keys must be a bool, got a str",
        ),
        ("Plistlib.load(5)", "#load's fp must be a file opened as bytes, got an int"),
        (
            "Plistlib.dump({}, Io.StringIO())",
            "#dump's fp must be a file opened as bytes, got a StringIO",
        ),
        ('Plistlib.UID("a")', "#UID's data must be an int, got a str"),
        ("Plistlib.FMT_XML.class_()()", "PlistFormat has no constructor"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)


def test_a_binary_property_list_holds_a_shared_list_once(
    capsys: pytest.CaptureFixture[str],
) -> None:
    shared = ["a", 1]
    expected = len(plistlib.dumps([shared] * 9, fmt=plistlib.FMT_BINARY))
    source = """
shared = ["a", 1]
data = Plistlib.dumps([shared] * 9, fmt=Plistlib.FMT_BINARY)
data.len().print()
read = Plistlib.loads(data)
read.at(0).is_identical(read.at(8)).print()
"""
    assert _printed(source, capsys) == f"{expected}\nTrue\n"


def test_a_binary_property_list_may_hold_itself(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
outer = {"n": 1}
outer.at_put("self", outer)
read = Plistlib.loads(Plistlib.dumps(outer, fmt=Plistlib.FMT_BINARY))
read.at("self").is_identical(read).print()
"""
    assert _printed(source, capsys) == "True\n"


def test_a_uid_is_converted_to_a_number(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
uid = Plistlib.UID(3)
int(uid).print()
float(uid).print()
Operator.index(uid).print()
"""
    assert _printed(source, capsys) == "3\n3.0\n3\n"
