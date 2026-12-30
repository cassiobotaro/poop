import shutil
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.shutil_ import Shutil

if TYPE_CHECKING:
    import pathlib

# Registering an archive format hands `shutil` a function of the program's
# own to keep for the process (ADR 154).
_LEFT_OUT = {
    "register_archive_format",
    "unregister_archive_format",
    "register_unpack_format",
    "unregister_unpack_format",
}


@pytest.fixture(autouse=True)
def _in(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.txt").write_text("hello", encoding="utf-8")
    (tmp_path / "tree" / "sub").mkdir(parents=True)
    (tmp_path / "tree" / "sub" / "x.py").write_text("x", encoding="utf-8")
    (tmp_path / "tree" / "sub" / "x.pyc").write_text("x", encoding="utf-8")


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


def test_shutil_mirrors_every_name_of_shutil_s_all() -> None:
    mirrored = {name for name in vars(Shutil) if is_message(name)}
    # `ReadError` is in no `__all__`, though `unpack_archive` raises it.
    assert mirrored == (set(shutil.__all__) - _LEFT_OUT) | {"ReadError"}


def test_shutil_is_named_shutil(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Shutil.name().print()", capsys) == "Shutil\n"


def test_shutil_has_no_instances() -> None:
    assert (
        "TypeError: Shutil has no instances — send its functions to the "
        'class, as in Shutil.copy("a.txt", "b.txt")'
    ) in _refusal("Shutil()")


def test_shutil_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Shutil = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Shutil.copy("a.txt", "b.txt").repr()', "'b.txt'"),
        ('Shutil.copy2(Path("a.txt"), Path("c.txt")).class_name()', "Path"),
        ('Shutil.copyfile("a.txt", "d.txt", follow_symlinks=False)', "d.txt"),
        ('Shutil.copymode("a.txt", "a.txt")', "None"),
        ('Shutil.copystat("a.txt", "a.txt")', "None"),
    ],
)
def test_a_copy_answers_its_destination(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_copyfileobj_copies_between_files(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
With(lambda: Path("a.txt").open("rb")).do(lambda s: With(lambda: Path("e.txt").open("wb")).do(lambda d: Shutil.copyfileobj(s, d, 2).print()))
Path("e.txt").read_text().print()
"""
    assert _printed(source, capsys) == "None\nhello\n"


def test_a_tree_is_copied_moved_and_removed(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Shutil.copytree("tree", "t2", ignore=Shutil.ignore_patterns("*.pyc")).print()
Glob.glob("t2/**/*", recursive=True).sorted().repr().print()
Shutil.copytree("tree", "t3", ignore=lambda d, names: names.filter(lambda n: n.endswith(".py"))).print()
Glob.glob("t3/**/*", recursive=True).sorted().repr().print()
Shutil.copytree(Path("tree"), Path("t3"), True, None, lambda s, d: Shutil.copy(s, d), False, True).class_name().print()
Shutil.move("t3", "t4", lambda s, d: Shutil.copy(s, d)).print()
Shutil.move("t4", "t5").print()
Shutil.rmtree("t5")
Path("t5").exists().print()
Shutil.rmtree("missing", True).print()
"""
    assert _printed(source, capsys) == (
        "t2\n['t2/sub', 't2/sub/x.py']\nt3\n['t3/sub', 't3/sub/x.pyc']\n"
        "Path\nt4\nt5\nFalse\nNone\n"
    )


def test_ignore_patterns_answers_a_block(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Shutil.ignore_patterns("*.pyc", "*.o")("d", ["a.py", "b.pyc", "c.o"]).sorted().repr().print()'
    assert _printed(source, capsys) == "['b.pyc', 'c.o']\n"


def test_an_archive_is_made_and_unpacked(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Shutil.make_archive("arch", "gztar", "tree").endswith("arch.tar.gz").print()
Shutil.make_archive(Path("dry"), "zip", root_dir="tree", base_dir="sub", verbose=1, dry_run=True).endswith("dry.zip").print()
Path("dry.zip").exists().print()
Shutil.unpack_archive("arch.tar.gz", "out", filter="data").print()
Shutil.unpack_archive(Path("arch.tar.gz"), Path("out2"), "gztar")
Glob.glob("out/**/*", recursive=True).sorted().repr().print()
Path("out2/sub/x.py").exists().print()
Shutil.get_archive_formats().map(lambda f: f.at(0)).sorted().repr().print()
Shutil.get_unpack_formats().at(0).len().print()
"""
    formats = sorted(name for name, _ in shutil.get_archive_formats())
    assert _printed(source, capsys) == (
        "True\nTrue\nFalse\nNone\n['out/sub', 'out/sub/x.py', 'out/sub/x.pyc']\n"
        f"True\n{formats!r}\n3\n"
    )


def test_the_system_is_asked(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Shutil.which("sh").endswith("sh").print()
Shutil.which("no-such-command-anywhere").print()
Shutil.which("sh", 1, "/nowhere").print()
Shutil.get_terminal_size((100, 30)).columns.class_name().print()
Shutil.get_terminal_size().lines.class_name().print()
u = Shutil.disk_usage(".")
(u.used <= u.total).print()
u.repr().startswith("usage(total=").print()
Shutil.chown("a.txt", group=None, user=None, follow_symlinks=True)
"""
    printed = _printed(
        source.replace(
            'Shutil.chown("a.txt", group=None, user=None, follow_symlinks=True)\n', ""
        ),
        capsys,
    )
    assert printed == "True\nNone\nNone\nint\nint\nTrue\nTrue\n"


def test_chown_to_the_owner_already_there_answers_none(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Shutil.chown("a.txt", Os.getuid(), Os.getgid()).print()\n'
        '(Path("a.txt").stat().st_uid == Os.getuid()).print()\n'
    )
    assert _printed(source, capsys) == "None\nTrue\n"


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        (
            "Shutil.SameFileError",
            'Shutil.copy("a.txt", "a.txt")',
            "'a.txt' and 'a.txt' are the same file",
        ),
        (
            "Shutil.Error",
            'Shutil.copyfile("a.txt", "a.txt")',
            "'a.txt' and 'a.txt' are the same file",
        ),
        (
            "OSError",
            'Shutil.copy("a.txt", "a.txt")',
            "'a.txt' and 'a.txt' are the same file",
        ),
        (
            "FileNotFoundError",
            'Shutil.copy("zz.txt", "b.txt")',
            "No such file or directory: 'zz.txt'",
        ),
        ("FileExistsError", 'Shutil.copytree("tree", "tree")', "File exists: 'tree'"),
        (
            "ValueError",
            'Shutil.make_archive("x", "nope")',
            "unknown archive format 'nope'",
        ),
        ("ValueError", 'Shutil.chown("a.txt")', "user and/or group must be set"),
        (
            "LookupError",
            'Shutil.chown("a.txt", "no-such-user-here")',
            "no such user: 'no-such-user-here'",
        ),
    ],
)
def test_a_failure_is_raised_as_its_mirror(
    kind: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, send, capsys) == f"{sentence}\n"


def test_the_exceptions_are_os_errors(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Shutil.SameFileError.is_subclass(Shutil.Error).print()
Shutil.Error.is_subclass(OSError).print()
Shutil.SpecialFileError.is_subclass(OSError).print()
"""
    assert _printed(source, capsys) == "True\nTrue\nTrue\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ('Shutil.copy(5, "x")', "#copy expects a str, a bytes or a path, got an int"),
        (
            'Shutil.copy("a.txt", "b.txt", follow_symlinks="yes")',
            "#copy's follow_symlinks must be a bool, got a str",
        ),
        (
            'Shutil.copyfileobj("a", "b")',
            "#copyfileobj's fsrc must be a file, got a str",
        ),
        (
            'Shutil.copytree("tree", "t9", ignore=5)',
            "#copytree expects a block over a directory and its names, got an int",
        ),
        (
            'Shutil.copytree("tree", "t9", ignore=lambda d, n: [1])',
            "#copytree's ignored name must be a str, got an int",
        ),
        (
            'Shutil.move("a.txt", "b.txt", 5)',
            "#move expects a block over a source and a destination, got an int",
        ),
        (
            'Shutil.rmtree("x", "yes")',
            "#rmtree's ignore_errors must be a bool, got a str",
        ),
        (
            'Shutil.make_archive("x", 5)',
            "#make_archive's format must be a str, got an int",
        ),
        (
            'Shutil.unpack_archive("x", filter=5)',
            "#unpack_archive's filter must be a str, got an int",
        ),
        (
            'Shutil.chown("a.txt", 1.5)',
            "#chown's user must be a str or an int, got a float",
        ),
        (
            'Shutil.chown("a.txt", 0, dir_fd="d")',
            "#chown's dir_fd must be an int, got a str",
        ),
        (
            'Shutil.rmtree("d", dir_fd="d")',
            "#rmtree's dir_fd must be an int, got a str",
        ),
        ('Shutil.which("sh", "1")', "#which's mode must be an int, got a str"),
        (
            'Shutil.get_terminal_size(["a", 1])',
            "#get_terminal_size's fallback must be an int, got a str",
        ),
        (
            "Shutil.ignore_patterns(5)",
            "#ignore_patterns's pattern must be a str, got an int",
        ),
        (
            "Shutil.disk_usage(None)",
            "#disk_usage expects a str, a bytes or a path, got a NoneType",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert f"TypeError: {message}" in _refusal(send)


def test_a_bytes_path_answers_a_bytes_destination(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = """
Shutil.copy(b"a.txt", b"b.txt").print()
Shutil.move(b"b.txt", b"c.txt").print()
Shutil.copytree(b"tree", b"tree2").print()
Shutil.rmtree(b"tree2")
(Shutil.disk_usage(b".").total > 0).print()
"""
    assert _printed(source, capsys) == "b'b.txt'\nb'c.txt'\nb'tree2'\nTrue\n"
    assert not (tmp_path / "tree2").exists()
