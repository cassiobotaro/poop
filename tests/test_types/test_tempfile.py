import tempfile
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.tempfile_ import Tempfile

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


def test_tempfile_mirrors_every_name_of_tempfile_s_all() -> None:
    # `mkstemp` answers a descriptor and `tempdir` is the module's setting.
    mirrored = {name for name in vars(Tempfile) if is_message(name)}
    assert mirrored == set(tempfile.__all__) - {"mkstemp", "tempdir"}


def test_tempfile_is_named_tempfile(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Tempfile.name().print()", capsys) == "Tempfile\n"


def test_tempfile_has_no_instances() -> None:
    assert (
        "TypeError: Tempfile has no instances — send its functions to the "
        "class, as in Tempfile.TemporaryFile()"
    ) in _refusal("Tempfile()")


def test_tempfile_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Tempfile = 1")


def test_a_temporary_file_is_a_file(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
f = Tempfile.TemporaryFile(dir={str(tmp_path)!r})
f.class_name().print()
f.write(b"hello").print()
f.seek(0)
f.read().print()
f.close()
With(lambda: Tempfile.TemporaryFile("w+t", encoding="utf-8")).do(lambda g: g.write("text").print())
"""
    assert _printed(source, capsys) == "File\n5\nb'hello'\n4\n"


def test_a_named_temporary_file_has_a_name(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
n = Tempfile.NamedTemporaryFile("w", suffix=".txt", prefix="poop-", dir=Path({str(tmp_path)!r}), delete=False)
n.write("x")
n.close()
p = Path(n.name)
p.suffix.print()
p.name.startswith("poop-").print()
p.read_text().print()
With(lambda: Tempfile.NamedTemporaryFile(dir={str(tmp_path)!r})).do(lambda g: Path(g.name).exists().print())
"""
    assert _printed(source, capsys) == ".txt\nTrue\nx\nTrue\n"
    assert [p.suffix for p in tmp_path.iterdir()] == [".txt"]


def test_a_spooled_file_is_a_file(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
s = Tempfile.SpooledTemporaryFile(10, "w+")
s.write("short")
s.seek(0)
s.read().print()
s.close()
"""
    assert _printed(source, capsys) == "short\n"


def test_a_temporary_directory_is_removed(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
d = Tempfile.TemporaryDirectory(prefix="poop-", dir={str(tmp_path)!r})
Path(d.name).name.startswith("poop-").print()
Path(d.name).joinpath("a.txt").write_text("hi")
d.cleanup()
Path(d.name).exists().print()
With(lambda: Tempfile.TemporaryDirectory(dir=Path({str(tmp_path)!r}))).do(lambda name: Path(name).joinpath("b.txt").write_text("hi").print())
kept = Tempfile.TemporaryDirectory(dir={str(tmp_path)!r}, delete=False, ignore_cleanup_errors=True)
With(lambda: kept).do(lambda name: name.class_name().print())
Path(kept.name).exists().print()
"""
    assert _printed(source, capsys) == "True\nFalse\n2\nstr\nTrue\n"
    assert len(list(tmp_path.iterdir())) == 1


def test_mkdtemp_answers_a_new_directory(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
m = Tempfile.mkdtemp(suffix="-x", dir=Path({str(tmp_path)!r}))
Path(m).is_dir().print()
m.endswith("-x").print()
Tempfile.mktemp(".poop", dir={str(tmp_path)!r}).endswith(".poop").print()
"""
    assert _printed(source, capsys) == "True\nTrue\nTrue\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Tempfile.gettempdir()", tempfile.gettempdir()),
        ("Tempfile.gettempdirb()", repr(tempfile.gettempdirb())),
        ("Tempfile.gettempprefix()", tempfile.gettempprefix()),
        ("Tempfile.gettempprefixb()", repr(tempfile.gettempprefixb())),
        ("Tempfile.TMP_MAX", str(tempfile.TMP_MAX)),
    ],
)
def test_a_function_answers_what_tempfile_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        ("ValueError", 'Tempfile.TemporaryFile("q")', "invalid mode: 'q'"),
        (
            "FileNotFoundError",
            'Tempfile.TemporaryDirectory(dir="/no/such/dir")',
            "No such file or directory: '/no/such/dir/",
        ),
    ],
)
def test_a_failure_is_raised_as_its_mirror(
    kind: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, send, capsys).startswith(sentence)


@pytest.mark.parametrize(
    ("send", "message"),
    [
        (
            "Tempfile.TemporaryFile(5)",
            "#TemporaryFile's mode must be a str, got an int",
        ),
        (
            'Tempfile.TemporaryFile("w", "1")',
            "#TemporaryFile's buffering must be an int, got a str",
        ),
        (
            "Tempfile.NamedTemporaryFile(suffix=1)",
            "#NamedTemporaryFile's suffix must be a str, got an int",
        ),
        (
            "Tempfile.NamedTemporaryFile(delete=1)",
            "#NamedTemporaryFile's delete must be a bool, got an int",
        ),
        (
            'Tempfile.SpooledTemporaryFile("1")',
            "#SpooledTemporaryFile's max_size must be an int, got a str",
        ),
        (
            "Tempfile.mkdtemp(dir=5)",
            "#mkdtemp's dir must be a str or a path, got an int",
        ),
        ("Tempfile.mktemp(5)", "#mktemp's suffix must be a str, got an int"),
        (
            "Tempfile.TemporaryDirectory(delete=1)",
            "#TemporaryDirectory's delete must be a bool, got an int",
        ),
        (
            "Tempfile.TemporaryDirectory(prefix=[])",
            "#TemporaryDirectory's prefix must be a str, got a list",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert f"TypeError: {message}" in _refusal(send)
