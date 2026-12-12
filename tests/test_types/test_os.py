# ruff: noqa: PTH109 — `Os.getcwd` is held to `os.getcwd`
import os
import posixpath
lazy import pathlib

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.exceptions import PoopExcMeta
from poop.types.os_ import Os, OsPath

# The names ADR 278 mirrors from `os`; everything else in the module, `fork`,
# the `exec*` family, `system` and `kill` among them, stays out.
_OS_NAMES = {"getcwd", "listdir", "mkdir", "remove", "rename", "environ", "path"}

# `os.path`'s names left out: a descriptor and a stat result POOP does not
# hand out, `commonprefix`, deprecated in 3.15, and `realpath`'s third and
# fourth kinds of strictness.
_PATH_LEFT_OUT = {
    "sameopenfile",
    "samestat",
    "commonprefix",
    "ALLOW_MISSING",
    "ALL_BUT_LAST",
}


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(send: str, kind: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_os_mirrors_only_the_names_adr_278_keeps() -> None:
    assert {name for name in vars(Os) if is_message(name)} == _OS_NAMES
    assert set(dir(os)) >= _OS_NAMES


def test_os_path_mirrors_posixpath_but_what_it_leaves_out() -> None:
    mirrored = {name for name in vars(OsPath) if is_message(name)}
    assert mirrored == set(posixpath.__all__) - _PATH_LEFT_OUT
    assert set(posixpath.__all__) >= _PATH_LEFT_OUT


@pytest.mark.parametrize(
    "name", ["system", "fork", "execv", "kill", "popen", "spawnv", "_exit"]
)
def test_nothing_that_runs_a_process_is_reachable(name: str) -> None:
    assert not hasattr(Os, name)


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Os.name()", "Os"),
        ("Os.path.name()", "Os.path"),
        ("Os.environ.class_().name()", "Os.environ"),
    ],
)
def test_the_classes_are_named(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            "Os()",
            "Os has no instances — send its functions to the class, as in Os.getcwd()",
        ),
        (
            "Os.path()",
            "Os.path has no instances — send its functions to it, "
            'as in Os.path.join("a", "b.txt")',
        ),
        (
            "Os.environ.class_()()",
            "Os.environ has no constructor — it is the one environment, "
            'as in Os.environ.at("HOME")',
        ),
    ],
)
def test_none_of_them_has_instances(source: str, sentence: str) -> None:
    assert _refusal(source) == f"TypeError: {sentence} (line 1)"


def test_getcwd(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Os.getcwd().print()", capsys) == f"{os.getcwd()}\n"


def test_a_directory_is_made_listed_renamed_and_emptied(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
root = {str(tmp_path)!r}
made = Os.path.join(root, "made")
Os.mkdir(made)
Path(made).joinpath("a.txt").write_text("hi")
Os.listdir(made).repr().print()
Os.rename(Os.path.join(made, "a.txt"), Os.path.join(made, "b.txt"))
Os.listdir(Path(made)).repr().print()
Os.remove(Os.path.join(made, "b.txt"))
Os.listdir(made).len().print()
"""
    assert _printed(source, capsys) == "['a.txt']\n['b.txt']\n0\n"


def test_mkdir_takes_a_mode(tmp_path: pathlib.Path) -> None:
    Interpreter().run_source(f"Os.mkdir({str(tmp_path / 'm')!r}, 0o700)")
    assert (tmp_path / "m").stat().st_mode & 0o777 == 0o700 & ~_umask()


def _umask() -> int:
    current = os.umask(0)
    os.umask(current)
    return current


def test_listdir_reads_the_working_directory_by_default(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "x").write_text("")
    assert _printed("Os.listdir().repr().print()", capsys) == "['x']\n"


@pytest.mark.parametrize(
    ("send", "kind", "sentence"),
    [
        ('Os.remove("nope.txt")', "FileNotFoundError", "'nope.txt'"),
        ('Os.listdir("nope")', "FileNotFoundError", "'nope'"),
        ('Os.rename("nope", "other")', "FileNotFoundError", "'nope' -> 'other'"),
        ('Os.path.getsize("nope")', "OSError", "'nope'"),
    ],
)
def test_a_missing_file_is_oserrors_mirror(  # noqa: PLR0913, PLR0917 — the case and three fixtures
    send: str,
    kind: str,
    sentence: str,
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    assert _caught(send, kind, capsys) == f"No such file or directory: {sentence}\n"


def test_mkdir_on_an_existing_directory(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        _caught(f"Os.mkdir({str(tmp_path)!r})", "FileExistsError", capsys)
        == f"File exists: {str(tmp_path)!r}\n"
    )


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ("Os.remove(1)", "#remove expects a str or a path, got an int"),
        ('Os.mkdir("d", "rw")', "#mkdir's mode must be an int, got a str"),
        ('Os.path.join("a", 1)', "#join expects a str or a path, got an int"),
        (
            'Os.path.realpath("a", strict=1)',
            "#realpath's strict must be a bool, got an int",
        ),
        ("Os.environ.at(1)", "#at's key must be a str, got an int"),
        ('Os.environ.at_put("POOP_K", 1)', "#at_put's value must be a str, got an int"),
        (
            'Os.environ.setdefault("POOP_K", 1)',
            "#setdefault's default must be a str, got an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poops_words(source: str, sentence: str) -> None:
    assert _refusal(source) == f"TypeError: {sentence} (line 1)"


def test_environ_reads_and_writes_the_processs_environment(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("POOP_A", "1")
    monkeypatch.delenv("POOP_B", raising=False)
    source = """
Os.environ.at("POOP_A").print()
Os.environ.get("POOP_A").print()
Os.environ.includes("POOP_B").print()
Os.environ.get("POOP_B").print()
Os.environ.get("POOP_B", "none set").print()
Os.environ.at_put("POOP_B", "2")
Os.environ.setdefault("POOP_B", "3").print()
Subprocess.check_output(["sh", "-c", "echo $POOP_B"], text=True).strip().print()
Os.environ.pop("POOP_B").print()
Os.environ.pop("POOP_B", "gone").print()
Os.environ.keys().includes("POOP_A").print()
Os.environ.values().includes("1").print()
Os.environ.items().includes(("POOP_A", "1")).print()
(Os.environ.len() == Os.environ.copy().len()).print()
Os.environ.copy().at("POOP_A").print()
"""
    assert _printed(source, capsys) == (
        "1\n1\nFalse\nNone\nnone set\n2\n2\n2\ngone\nTrue\nTrue\nTrue\nTrue\n1\n"
    )
    assert "POOP_B" not in os.environ


@pytest.mark.parametrize("send", ['at("POOP_NONE")', 'pop("POOP_NONE")'])
def test_a_missing_variable_is_a_key_error(
    send: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("POOP_NONE", raising=False)
    assert (
        _caught(f"Os.environ.{send}", "KeyError", capsys)
        == "Os.environ has no key 'POOP_NONE'\n"
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ('at_put("POOP=A", "1")', "ValueError: illegal environment variable name"),
        ('at_put("POOP_A", "1\\x00")', "ValueError: embedded null byte"),
        ('setdefault("POOP=A", "1")', "ValueError: illegal environment variable name"),
        ('at_put("", "1")', "OSError: Invalid argument"),
    ],
)
def test_a_variable_the_system_refuses_is_raised_as_its_mirror(
    send: str, sentence: str
) -> None:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(f"Os.environ.{send}")
    assert str(exc_info.value).startswith(sentence)
    assert isinstance(type(exc_info.value.__cause__), PoopExcMeta)


def test_environ_prints_as_python_does() -> None:
    printed = str(Os.environ)
    assert repr(Os.environ) == printed
    assert printed.startswith("environ({")
    assert printed.endswith("})")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Os.path.join("a", "b", "c.txt")', "a/b/c.txt"),
        ('Os.path.join(Path("a"), "b")', "a/b"),
        ('Os.path.basename("a/b.txt")', "b.txt"),
        ('Os.path.dirname("a/b.txt")', "a"),
        ('Os.path.split("a/b.txt").repr()', "('a', 'b.txt')"),
        ('Os.path.splitext("a/b.tar.gz").repr()', "('a/b.tar', '.gz')"),
        ('Os.path.splitdrive("/a").repr()', "('', '/a')"),
        ('Os.path.splitroot("/a/b").repr()', "('', '/', 'a/b')"),
        ('Os.path.normpath("a//b/../c")', "a/c"),
        ('Os.path.normcase("A/b")', "A/b"),
        ('Os.path.isabs("/a")', "True"),
        ('Os.path.commonpath(["/a/b", "/a/c"])', "/a"),
        ('Os.path.relpath("/a/b/c", "/a")', "b/c"),
        ('Os.path.expanduser("~") == Path.home().as_posix()', "True"),
        ("Os.path.sep", "/"),
        ("Os.path.curdir", "."),
        ("Os.path.pardir", ".."),
        ("Os.path.extsep", "."),
        ("Os.path.pathsep", ":"),
        ("Os.path.devnull", "/dev/null"),
        ("Os.path.altsep", "None"),
        ("Os.path.supports_unicode_filenames", "False"),
    ],
)
def test_os_path_answers_as_python_does(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_os_path_reads_the_disk(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("POOP_DIR", "here")
    (tmp_path / "f.txt").write_text("hello")
    (tmp_path / "link").symlink_to(tmp_path / "f.txt")
    source = """
Os.path.exists("f.txt").print()
Os.path.lexists("link").print()
Os.path.isfile("f.txt").print()
Os.path.isdir(".").print()
Os.path.islink("link").print()
Os.path.ismount("/").print()
Os.path.isjunction("f.txt").print()
Os.path.isdevdrive("f.txt").print()
Os.path.getsize("f.txt").print()
(Os.path.getmtime("f.txt") > 0).print()
(Os.path.getatime("f.txt") > 0).print()
(Os.path.getctime("f.txt") > 0).print()
Os.path.samefile("link", "f.txt").print()
(Os.path.realpath("link") == Os.path.abspath("f.txt")).print()
Os.path.realpath("f.txt", strict=True).endswith("f.txt").print()
Os.path.relpath(Os.path.abspath("f.txt")).print()
Os.path.expandvars("$POOP_DIR/x").print()
"""
    assert _printed(source, capsys) == (
        "True\nTrue\nTrue\nTrue\nTrue\nTrue\nFalse\nFalse\n5\n"
        "True\nTrue\nTrue\nTrue\nTrue\nTrue\nf.txt\nhere/x\n"
    )
