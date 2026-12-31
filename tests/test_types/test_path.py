import pathlib

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.path_ import Path, PurePath


@pytest.fixture(autouse=True)
def _in_tmp(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


# Python's names that are not messages here: `parser` is a module, and
# `with_segments` is the hook a subclass overrides to build its siblings.
# `as_uri` is on `Path` alone: 3.15 deprecates it on the pure paths.
_NOT_MIRRORED = {"parser"}


def _messages(cls: type) -> set[str]:
    return {n for c in cls.__mro__ for n in vars(c) if is_message(n)}


def test_path_answers_every_public_name_of_python_s_path() -> None:
    # A later Python's new method fails here rather than going unmirrored.
    native = {n for n in dir(pathlib.Path) if not n.startswith("_")}
    assert native - _NOT_MIRRORED <= _messages(Path)
    assert not _NOT_MIRRORED & _messages(Path)


def test_pure_path_answers_every_pure_name_of_python_s() -> None:
    native = {n for n in dir(pathlib.PurePath) if not n.startswith("_")}
    expected = native - _NOT_MIRRORED - {"as_uri"}
    assert expected <= _messages(PurePath)


def test_path_is_named_path(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Path.name().print()", capsys) == "Path\n"


def test_import_pathlib_names_path() -> None:
    with pytest.raises(ValidationError, match="pathlib is already in scope as Path"):
        Interpreter().run_source("import pathlib")


def test_open_names_path_open() -> None:
    with pytest.raises(ValidationError, match=r"Path\(\"data.txt\"\).open\(\)"):
        Interpreter().run_source('open("x")')


@pytest.mark.parametrize(
    ("expression", "printed"),
    [
        ('(Path("data") / "in.txt")', "data/in.txt"),
        ('("data" / Path("in.txt"))', "data/in.txt"),
        ('Path("a").joinpath("b", Path("c"))', "a/b/c"),
        ('Path("a/b.tar.gz").suffix', ".gz"),
        ('Path("a/b.tar.gz").suffixes', ".tar .gz"),
        ('Path("a/b.tar.gz").stem', "b.tar"),
        ('Path("a/b.txt").name', "b.txt"),
        ('Path("a/b.txt").parent', "a"),
        ('Path("/a/b").parts', "/ a b"),
        ('Path("/a/b").anchor', "/"),
        ('Path("a/b").parents.len()', "2"),
        ('Path("a/b.txt").with_suffix(".md")', "a/b.md"),
        ('Path("a/b.txt").with_name("c.txt")', "a/c.txt"),
        ('Path("a/b.txt").with_stem("c")', "a/c.txt"),
        ('Path("/a/b").relative_to("/a")', "b"),
        ('Path("/a/b").is_relative_to("/c")', "False"),
        ('Path("a/b.py").full_match("a/*.py")', "True"),
        ('Path("a/b.py").match("*.py")', "True"),
        ('Path("a").is_absolute()', "False"),
        ('Path.PureWindowsPath("C:/a/b").drive', "C:"),
        ('Path.PurePosixPath("a") == Path.PurePosixPath("a")', "True"),
        ('Path("a") < Path("b")', "True"),
        ('Path("a") != Path("b")', "True"),
        ('Path("a") != Path("a")', "False"),
        ('Path("a") <= Path("a")', "True"),
        ('Path("b") > Path("a")', "True"),
        ('Path("a") >= Path("b")', "False"),
        ('{Path("a"): 1}.at(Path("a"))', "1"),
        ('Path("a").repr()', "Path('a')"),
        ('Path("/a b").as_uri()', "file:///a%20b"),
    ],
)
def test_pure_messages_answer_as_python_s(
    expression: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({expression}).print()", capsys) == f"{printed}\n"


def test_a_file_is_written_and_read_back(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'p = Path("notes.txt")\n'
        'p.write_text("one\\ntwo\\n").print()\n'
        "p.read_text().print(end='')\n"
        "p.exists().print()\n"
        "p.is_file().print()\n"
        "p.stat().st_size.print()\n"
    )
    assert _printed(source, capsys) == "8\none\ntwo\nTrue\nTrue\n8\n"


def test_bytes_are_written_and_read_back(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'p = Path("b.bin")\np.write_bytes(b"\\x00\\x01").print()\np.read_bytes().print()'
    assert _printed(source, capsys) == "2\nb'\\x00\\x01'\n"


def test_an_open_file_walks_its_lines_and_closes_under_with(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'p = Path("l.txt")\n'
        'With(lambda: p.open("w")).do(lambda f: f.write("a\\nb\\n"))\n'
        "With(lambda: p.open()).do(lambda f: f.do(lambda line: line.strip().print()))\n"
        "f = p.open()\n"
        "f.readline().print(end='')\n"
        "f.tell().print()\n"
        "f.seek(0).print()\n"
        "f.readlines().len().print()\n"
        "f.close()\n"
        "f.closed.print()\n"
    )
    assert _printed(source, capsys) == "a\nb\na\n2\n0\n2\nTrue\n"


def test_a_binary_file_reads_bytes(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'p = Path("b.bin")\n'
        'With(lambda: p.open("wb")).do(lambda f: f.writelines([b"ab", b"c"]))\n'
        'With(lambda: p.open("rb")).do(lambda f: f.read(2).print())\n'
    )
    assert _printed(source, capsys) == "b'ab'\n"


def test_a_text_file_refuses_bytes() -> None:
    source = 'With(lambda: Path("t.txt").open("w")).do(lambda f: f.write(b"x"))'
    assert "#write expects a str, got a bytes" in _refusal(source)


@pytest.mark.parametrize(
    ("answer", "sentence"),
    [
        ("stat()", "stat_result has no constructor — Path.stat answers one"),
        ("info()", "PathInfo has no constructor — Path.info answers one"),
    ],
    ids=["stat", "info"],
)
def test_what_a_path_answers_has_no_constructor(answer: str, sentence: str) -> None:
    source = f'Path("t.txt").touch()\nPath("t.txt").{answer}.class_()()'
    assert sentence in _refusal(source)


def test_a_file_has_no_constructor() -> None:
    assert "File has no constructor" in _refusal(
        'Path("t.txt").touch()\nf = Path("t.txt").open()\nf.class_()()'
    )


def test_directories_are_made_listed_walked_and_removed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'd = Path("d")\n'
        "(d / 'sub').mkdir(parents=True)\n"
        "(d / 'a.txt').touch()\n"
        "(d / 'sub' / 'b.txt').touch()\n"
        "d.iterdir().map(lambda p: p.name).sorted().print()\n"
        "d.glob('*.txt').map(lambda p: p.name).sorted().print()\n"
        "d.rglob('*.txt').map(lambda p: p.name).sorted().print()\n"
        "d.walk().map(lambda t: t.at(2).len()).sorted().print()\n"
        "(d / 'sub' / 'b.txt').unlink()\n"
        "(d / 'sub').rmdir()\n"
        "(d / 'sub').exists().print()\n"
    )
    assert _printed(source, capsys) == ("a.txt sub\na.txt\na.txt b.txt\n1 1\nFalse\n")


def test_a_top_down_walk_is_pruned_through_its_dirnames(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "Path('w/skip').mkdir(parents=True)\n"
        "Path('w/keep').mkdir()\n"
        "Path('w/skip/x').touch()\n"
        "visit = lambda t: [\n"
        "    t.at(1).includes('skip').if_true(lambda: t.at(1).remove('skip')),\n"
        "    t.at(0).name,\n"
        "].at(1)\n"
        "Path('w').walk().map(visit).sorted().print()\n"
    )
    assert _printed(source, capsys) == "keep w\n"


def test_files_are_copied_moved_renamed_and_linked(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'a = Path("a.txt")\n'
        'a.write_text("x")\n'
        'a.copy("b.txt").read_text().print()\n'
        'Path("d").mkdir()\n'
        'Path("b.txt").copy_into("d").print()\n'
        'Path("b.txt").move("c.txt").print()\n'
        'Path("c.txt").rename("e.txt").print()\n'
        'Path("e.txt").replace("f.txt").print()\n'
        'Path("f.txt").move_into("d").print()\n'
        'Path("l.txt").symlink_to("a.txt")\n'
        'Path("l.txt").is_symlink().print()\n'
        'Path("l.txt").readlink().print()\n'
        'Path("h.txt").hardlink_to("a.txt")\n'
        'Path("h.txt").samefile("a.txt").print()\n'
        "a.chmod(0o600)\n"
        "a.stat().st_mode.format('o').print()\n"
    )
    assert _printed(source, capsys) == (
        "x\nd/b.txt\nc.txt\ne.txt\nf.txt\nd/f.txt\nTrue\na.txt\nTrue\n100600\n"
    )


def test_the_class_side_answers_paths_on_this_machine(
    capsys: pytest.CaptureFixture[str], tmp_path: pathlib.Path
) -> None:
    source = (
        "Path.cwd().print()\n"
        'Path("x").absolute().print()\n'
        'Path("x").resolve().print()\n'
        'Path.from_uri("file:///a").print()\n'
        "Path.home().is_absolute().print()\n"
        'Path("~").expanduser().is_absolute().print()\n'
    )
    here = tmp_path.resolve()
    assert _printed(source, capsys) == f"{here}\n{here}/x\n{here}/x\n/a\nTrue\nTrue\n"


def test_info_answers_the_kind(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'Path("t").touch()\n'
        'i = Path("t").info()\n'
        "i.exists().print()\n"
        "i.is_file().print()\n"
        "i.is_dir().print()\n"
        "i.is_symlink().print()\n"
    )
    assert _printed(source, capsys) == "True\nTrue\nFalse\nFalse\n"


@pytest.mark.parametrize(
    ("source", "kind", "sentence"),
    [
        (
            'Path("nope.txt").read_text()',
            "FileNotFoundError",
            "No such file or directory: 'nope.txt'",
        ),
        ('Path("d").mkdir()\nPath("d").mkdir()', "FileExistsError", "File exists: 'd'"),
        (
            'Path("d").mkdir()\nPath("d").read_text()',
            "IsADirectoryError",
            "Is a directory: 'd'",
        ),
        (
            'Path("f").touch()\nPath("f/x").read_text()',
            "NotADirectoryError",
            "Not a directory: 'f/x'",
        ),
        (
            'Path("/a").relative_to("/b")',
            "ValueError",
            "'/a' is not in the subpath of '/b'",
        ),
    ],
)
def test_a_failure_on_the_disk_is_raised_as_its_mirror(
    source: str, kind: str, sentence: str
) -> None:
    assert f"{kind}: {sentence}" in _refusal(source)


def test_a_mirrored_os_error_is_caught_by_name_and_by_parent(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Try(lambda: Path("nope").read_text()).except_(FileNotFoundError, '
        "lambda e: e.kind().name().print()).run()\n"
        'Try(lambda: Path("nope").unlink()).except_(OSError, '
        "lambda e: e.message().print()).run()\n"
        "PermissionError.superclass().name().print()\n"
    )
    assert _printed(source, capsys) == (
        "FileNotFoundError\nNo such file or directory: 'nope'\nOSError\n"
    )


def test_walk_hands_a_failure_to_its_block(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Path("nope").walk(on_error=lambda e: e.kind().name().print()).sorted()'
    assert _printed(source, capsys) == "FileNotFoundError\n"


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ("Path(5)", "#Path expects a str or a path, got an int"),
        ('Path("a").with_suffix(1)', "#with_suffix's suffix must be a str, got an int"),
        ('Path("a").write_text(1)', "#write_text's data must be a str, got an int"),
        ('Path("a").mkdir("x")', "#mkdir's mode must be an int, got a str"),
        ('Path("a").walk().at(0)', "path_iterator does not understand #at"),
        ('Path("a") / 5', "Path does not understand #/ with an int"),
        ('5 / Path("a")', "int does not understand #/ with a Path"),
        ('Path("a") < 3', "Path does not understand #< with an int"),
        (
            'Path("a") <= Path.PureWindowsPath("b")',
            "Path does not understand #<= with a PureWindowsPath",
        ),
    ],
)
def test_a_wrong_argument_is_refused_in_poop_s_words(
    source: str, sentence: str
) -> None:
    assert sentence in _refusal(source)


def test_unsupported_operation_is_a_class_side_mirror(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "Path.UnsupportedOperation.superclass().name().print()"
    assert _printed(source, capsys) == "NotImplementedError\n"


def test_the_kind_questions_answer_as_python_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'p = Path("k.txt")\n'
        "p.touch()\n"
        "[p.is_dir(), p.is_junction(), p.is_mount(), p.is_socket(), p.is_fifo(),\n"
        " p.is_block_device(), p.is_char_device()].print()\n"
        "p.lstat().st_nlink.print()\n"
        "(p.owner() == p.group()).class_().name().print()\n"
        "p.stat().st_mtime.class_().name().print()\n"
    )
    assert _printed(source, capsys) == (
        "False False False False False False False\n1\nbool\nfloat\n"
    )


def test_a_file_answers_its_state(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'f = Path("s.txt").open("w+", encoding="utf-8")\n'
        "[f.readable(), f.writable(), f.seekable(), f.isatty()].print()\n"
        "f.name.print()\n"
        "f.mode.print()\n"
        "f.encoding.print()\n"
        'f.write("abc")\n'
        "f.truncate(1).print()\n"
        "f.flush()\n"
        "f.close()\n"
        'Path("s.txt").read_text().print()\n'
    )
    assert _printed(source, capsys) == "True True True False\ns.txt\nw+\nutf-8\n1\na\n"


def test_a_field_is_a_read_only_attribute(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed('Path("a/b.txt").parent.name.print()', capsys) == "a\n"
    assert "Path computes #suffix — it cannot be assigned" in _refusal(
        'p = Path("a.txt")\np.suffix = ".md"'
    )


def test_mkdir_gives_the_parents_it_makes_their_own_mode(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Path("a/b/c").mkdir(0o750, parents=True, parent_mode=0o700)\n'
        '["a", "a/b", "a/b/c"].do(\n'
        "    lambda p: (Path(p).stat().st_mode & 0o777).format('o').print()\n"
        ")\n"
    )
    assert _printed(source, capsys) == "700\n700\n750\n"
