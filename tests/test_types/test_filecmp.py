import filecmp
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.filecmp_ import Filecmp

if TYPE_CHECKING:
    import pathlib


@pytest.fixture(autouse=True)
def _in(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    for side in ("a", "b"):
        (tmp_path / side / "s").mkdir(parents=True)
        (tmp_path / side / "x.txt").write_text("same", encoding="utf-8")
        (tmp_path / side / "s" / "in.txt").write_text(
            side * len(side), encoding="utf-8"
        )
    (tmp_path / "a" / "y.txt").write_text("left", encoding="utf-8")
    (tmp_path / "b" / "y.txt").write_text("right!", encoding="utf-8")
    (tmp_path / "a" / "only.txt").write_text("z", encoding="utf-8")
    (tmp_path / "b" / "extra.txt").write_text("z", encoding="utf-8")


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_filecmp_mirrors_every_name_of_filecmp_s_all() -> None:
    mirrored = {name for name in vars(Filecmp) if is_message(name)}
    assert mirrored == set(filecmp.__all__)


def test_filecmp_is_named_filecmp(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Filecmp.name().print()", capsys) == "Filecmp\n"


def test_filecmp_has_no_instances() -> None:
    assert (
        "TypeError: Filecmp has no instances — send its functions to the "
        'class, as in Filecmp.cmp("a.txt", "b.txt")'
    ) in _refusal("Filecmp()")


def test_filecmp_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Filecmp = 1")


def test_files_are_compared(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Filecmp.cmp("a/x.txt", Path("b/x.txt")).print()
Filecmp.cmp("a/y.txt", "b/y.txt", False).print()
Filecmp.cmp("a/y.txt", "b/y.txt", shallow=True).print()
Filecmp.cmpfiles("a", Path("b"), ["x.txt", "y.txt", "nope"]).repr().print()
Filecmp.cmpfiles("a", "b", ("x.txt",), False).repr().print()
Filecmp.clear_cache().print()
Filecmp.DEFAULT_IGNORES.includes("__pycache__").print()
"""
    assert _printed(source, capsys) == (
        "True\nFalse\nFalse\n(['x.txt'], ['y.txt'], ['nope'])\n"
        "(['x.txt'], [], [])\nNone\nTrue\n"
    )


def test_directories_are_compared(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
d = Filecmp.dircmp("a", Path("b"))
d.left.print()
d.right.class_name().print()
d.left_list.repr().print()
d.right_list.repr().print()
d.common.repr().print()
d.left_only.repr().print()
d.right_only.repr().print()
d.common_dirs.repr().print()
d.common_files.repr().print()
d.common_funny.repr().print()
d.same_files.repr().print()
d.diff_files.repr().print()
d.funny_files.repr().print()
d.subdirs.keys().repr().print()
d.subdirs.at("s").diff_files.repr().print()
d.print()
"""
    assert _printed(source, capsys) == (
        "a\nPath\n['only.txt', 's', 'x.txt', 'y.txt']\n"
        "['extra.txt', 's', 'x.txt', 'y.txt']\n['s', 'x.txt', 'y.txt']\n"
        "['only.txt']\n['extra.txt']\n['s']\n['x.txt', 'y.txt']\n[]\n"
        "['x.txt']\n['y.txt']\n[]\ndict_keys(['s'])\n['in.txt']\n<dircmp a b>\n"
    )


def test_a_dircmp_takes_python_s_parameters(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
d = Filecmp.dircmp("a", "b", ["y.txt"], ["only.txt"], shallow=False)
d.left_list.repr().print()
d.subdirs.at("s").diff_files.repr().print()
"""
    assert _printed(source, capsys) == "['s', 'x.txt']\n['in.txt']\n"


def test_a_dircmp_reports(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
d = Filecmp.dircmp("a", "b")
d.report().print()
d.report_partial_closure()
d.report_full_closure()
"""
    out = _printed(source, capsys)
    assert out.startswith("diff a b\nOnly in a : ['only.txt']\n")
    assert "None\n" in out
    assert out.count("diff a/s b/s") == 2


def test_a_missing_file_is_os_s_failure(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Try(lambda: Filecmp.cmp("nope", "a/x.txt")).except_(FileNotFoundError, lambda e: e.message().print()).run()
"""
    assert _printed(source, capsys) == "No such file or directory: 'nope'\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ('Filecmp.cmp(5, "a")', "#cmp expects a str or a path, got an int"),
        ('Filecmp.cmp("a", "b", "yes")', "#cmp's shallow must be a bool, got a str"),
        ('Filecmp.cmpfiles("a", "b", 5)', "#cmpfiles expects a collection, got an int"),
        (
            'Filecmp.cmpfiles("a", "b", [5])',
            "#cmpfiles's common must hold strs, got an int",
        ),
        (
            'Filecmp.cmpfiles("a", "b", None)',
            "#cmpfiles's common must be a collection of strs, got None",
        ),
        ('Filecmp.dircmp("a", 5)', "#dircmp expects a str or a path, got an int"),
        (
            'Filecmp.dircmp("a", "b", [1])',
            "#dircmp's ignore must hold strs, got an int",
        ),
        (
            'Filecmp.dircmp("a", "b", shallow="yes")',
            "#dircmp's shallow must be a bool, got a str",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)


def test_a_comparison_answers_what_it_leaves_out(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "d = Filecmp.dircmp('a', 'b', ignore=['x'])\n"
        "d.ignore.repr().print()\nd.hide.repr().print()"
    )
    assert capsys.readouterr().out == "['x']\n['.', '..']\n"
