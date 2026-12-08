import stat

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.stat_ import Stat


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_stat_mirrors_every_name_of_the_stat_module() -> None:
    # `stat` has no `__all__`: its public names are the ones it exports.
    # A later Python's new name fails here rather than going unmirrored.
    mirrored = {name for name in vars(Stat) if is_message(name)}
    assert mirrored == {name for name in vars(stat) if is_message(name)}


def test_stat_is_named_stat(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Stat.name().print()", capsys) == "Stat\n"


def test_stat_has_no_instances() -> None:
    assert (
        "TypeError: Stat has no instances — send its functions to the class, "
        'as in Stat.filemode(Path("a.txt").stat().st_mode)'
    ) in _refusal("Stat()")


def test_stat_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Stat = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Stat.S_IFDIR", str(stat.S_IFDIR)),
        ("Stat.S_IRWXU", str(stat.S_IRWXU)),
        ("Stat.ST_MODE", str(stat.ST_MODE)),
        ("Stat.UF_HIDDEN.class_name()", "int"),
        ("Stat.FILE_ATTRIBUTE_HIDDEN", str(stat.FILE_ATTRIBUTE_HIDDEN)),
        ("Stat.STATX_ATTR_VERITY", str(stat.STATX_ATTR_VERITY)),
    ],
)
def test_a_constant_is_an_int(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{printed}\n"


def test_a_mode_is_read(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
directory = Stat.S_IFDIR | 0o755
Stat.filemode(directory).print()
Stat.S_ISDIR(directory).print()
Stat.S_ISREG(directory).print()
Stat.S_IMODE(directory).print()
(Stat.S_IFMT(directory) == Stat.S_IFDIR).print()
Stat.filemode(Stat.S_IFREG | Stat.S_IRUSR | Stat.S_IWUSR).print()
Stat.S_ISLNK(Stat.S_IFLNK).print()
Stat.S_ISCHR(Stat.S_IFCHR).print()
Stat.S_ISBLK(Stat.S_IFBLK).print()
Stat.S_ISFIFO(Stat.S_IFIFO).print()
Stat.S_ISSOCK(Stat.S_IFSOCK).print()
Stat.S_ISDOOR(directory).print()
Stat.S_ISPORT(directory).print()
Stat.S_ISWHT(directory).print()
Stat.S_ISREG(True).print()
"""
    assert _printed(source, capsys) == (
        "drwxr-xr-x\nTrue\nFalse\n493\nTrue\n-rw-------\n"
        "True\nTrue\nTrue\nTrue\nTrue\nFalse\nFalse\nFalse\nFalse\n"
    )


def test_a_path_s_mode_is_read(
    tmp_path: object, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
mode = Path({str(tmp_path)!r}).stat().st_mode
Stat.S_ISDIR(mode).print()
Stat.filemode(mode).at(0).print()
"""
    assert _printed(source, capsys) == "True\nd\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            'Stat.filemode("x")',
            "TypeError: #filemode's mode must be an int, got a str",
        ),
        (
            "Stat.S_ISDIR(1.5)",
            "TypeError: #S_ISDIR's mode must be an int, got a float",
        ),
        (
            "Stat.S_IMODE(None)",
            "TypeError: #S_IMODE's mode must be an int, got a NoneType",
        ),
        (
            "Stat.S_IFMT(-1)",
            "OverflowError: #S_IFMT's mode must not be negative, got -1",
        ),
        (
            "Stat.filemode(2 ** 64)",
            "OverflowError: #filemode's mode is too large, got 18446744073709551616",
        ),
    ],
)
def test_a_wrong_mode_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)


def test_a_refusal_is_caught_as_its_mirror(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Try(lambda: Stat.filemode(-1)).except_(
    OverflowError, lambda e: e.class_name().print()
).run()
"""
    assert _printed(source, capsys) == "OverflowError\n"
