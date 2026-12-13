import quopri
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.quopri_ import Quopri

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


def test_quopri_mirrors_every_name_of_quopri_s_all() -> None:
    mirrored = {name for name in vars(Quopri) if is_message(name)}
    assert mirrored == set(quopri.__all__)


def test_quopri_is_named_quopri(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Quopri.name().print()", capsys) == "Quopri\n"


def test_quopri_has_no_instances() -> None:
    assert (
        "TypeError: Quopri has no instances — send its functions to the "
        'class, as in Quopri.encodestring(b"a=b")'
    ) in _refusal("Quopri()")


def test_quopri_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Quopri = 1")


def test_bytes_are_encoded_and_decoded(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Quopri.encodestring("café".encode("utf-8")).print()
Quopri.encodestring(b"a\\tb", True).print()
Quopri.encodestring(b"a b", header=True).print()
Quopri.decodestring(b"caf=C3=A9").decode("utf-8").print()
Quopri.decodestring(bytearray(b"a_b"), True).print()
Quopri.encodestring(memoryview(b"a=b")).print()
"""
    assert _printed(source, capsys) == (
        "b'caf=C3=A9'\nb'a=09b'\nb'a_b'\ncafé\nb'a b'\nb'a=3Db'\n"
    )


def test_files_are_encoded_and_decoded(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Path("in.bin").write_bytes(b"a=b\\tc\\n")
With(lambda: Path("in.bin").open("rb")).do(
    lambda i: With(lambda: Path("q.txt").open("wb")).do(
        lambda o: Quopri.encode(i, o, True).print()
    )
)
Path("q.txt").read_bytes().print()
out = Io.BytesIO()
Quopri.decode(Io.BytesIO(b"x=3Dy_z\\n"), out, True).print()
out.getvalue().print()
out2 = Io.BytesIO()
Quopri.encode(Io.BytesIO(b"a b"), out2, False, header=True)
out2.getvalue().print()
"""
    assert _printed(source, capsys) == (
        "None\nb'a=3Db=09c\\n'\nNone\nb'x=y z\\n'\nb'a_b'\n"
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            'Quopri.encodestring("a")',
            "#encodestring's s must be a bytes-like object, got a str",
        ),
        (
            "Quopri.decodestring(5)",
            "#decodestring's s must be a bytes-like object, got an int",
        ),
        (
            'Quopri.encodestring(b"a", "yes")',
            "#encodestring's quotetabs must be a bool, got a str",
        ),
        (
            'Quopri.decodestring(b"a", "x")',
            "#decodestring's header must be a bool, got a str",
        ),
        (
            "Quopri.encode(5, Io.BytesIO(), False)",
            "#encode's input must be a file opened as bytes, got an int",
        ),
        (
            "Quopri.decode(Io.BytesIO(), Io.StringIO())",
            "#decode's output must be a file opened as bytes, got a StringIO",
        ),
        (
            "Quopri.encode(Io.BytesIO(), Io.BytesIO(), 'yes')",
            "#encode's quotetabs must be a bool, got a str",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)
