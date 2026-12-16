import mimetypes
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.mimetypes_ import Mimetypes

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Iterator

# The class and the module's tables and flags are left out (ADR 150).
_LEFT_OUT = {
    "MimeTypes",
    "knownfiles",
    "inited",
    "suffix_map",
    "encodings_map",
    "types_map",
    "common_types",
}


@pytest.fixture(autouse=True)
def _fresh_table() -> Iterator[None]:
    # `add_type` and `init` change the one table the process keeps.
    yield
    mimetypes.init()


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_mimetypes_mirrors_every_function_of_mimetypes_s_all() -> None:
    mirrored = {name for name in vars(Mimetypes) if is_message(name)}
    assert mirrored == set(mimetypes.__all__) - _LEFT_OUT


def test_mimetypes_is_named_mimetypes(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Mimetypes.name().print()", capsys) == "Mimetypes\n"


def test_mimetypes_has_no_instances() -> None:
    assert (
        "TypeError: Mimetypes has no instances — send its functions to the "
        'class, as in Mimetypes.guess_type("page.html")'
    ) in _refusal("Mimetypes()")


def test_mimetypes_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Mimetypes = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        (
            'Mimetypes.guess_type("report.tar.gz").repr()',
            "('application/x-tar', 'gzip')",
        ),
        (
            'Mimetypes.guess_type("https://example.com/a.png").repr()',
            "('image/png', None)",
        ),
        ('Mimetypes.guess_type(Path("a.html")).repr()', "('text/html', None)"),
        ('Mimetypes.guess_type("nothing").repr()', "(None, None)"),
        ('Mimetypes.guess_type("a.rtf", False).repr()', "('application/rtf', None)"),
        ('Mimetypes.guess_file_type(Path("notes.txt")).repr()', "('text/plain', None)"),
        (
            'Mimetypes.guess_file_type("x.py", strict=False).repr()',
            "('text/x-python', None)",
        ),
        ('Mimetypes.guess_extension("text/html")', ".html"),
        ('Mimetypes.guess_extension("x/none").is_none()', "True"),
        (
            'Mimetypes.guess_all_extensions("image/jpeg").repr()',
            "['.jpg', '.jpe', '.jpeg', '.jfif']",
        ),
        ('Mimetypes.guess_all_extensions("x/none", False).repr()', "[]"),
    ],
)
def test_a_function_answers_what_mimetypes_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_add_type_teaches_the_table(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Mimetypes.add_type("text/x-poop", ".poop").print()
Mimetypes.guess_type("main.poop").repr().print()
Mimetypes.guess_extension("text/x-poop").print()
"""
    assert _printed(source, capsys) == "None\n('text/x-poop', None)\n.poop\n"


def test_a_types_file_is_read(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    table = tmp_path / "mime.types"
    table.write_text("text/x-poop\tpoop pp\n", encoding="utf-8")
    source = f"""
Mimetypes.read_mime_types({str(table)!r}).at(".pp").print()
Mimetypes.read_mime_types(Path({str(tmp_path / "missing")!r})).print()
Mimetypes.init([Path({str(table)!r})]).print()
Mimetypes.guess_type("a.pp").repr().print()
Mimetypes.init().print()
"""
    assert _printed(source, capsys) == (
        "text/x-poop\nNone\nNone\n('text/x-poop', None)\nNone\n"
    )


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ("Mimetypes.guess_type(5)", "#guess_type expects a str or a path, got an int"),
        (
            'Mimetypes.guess_type("a", "yes")',
            "#guess_type's strict must be a bool, got a str",
        ),
        (
            "Mimetypes.guess_file_type(None)",
            "#guess_file_type expects a str or a path, got a NoneType",
        ),
        (
            'Mimetypes.guess_file_type("a", strict="no")',
            "#guess_file_type's strict must be a bool, got a str",
        ),
        (
            "Mimetypes.guess_extension(5)",
            "#guess_extension's type must be a str, got an int",
        ),
        (
            "Mimetypes.guess_all_extensions([])",
            "#guess_all_extensions's type must be a str, got a list",
        ),
        ('Mimetypes.add_type("a/b", 5)', "#add_type's ext must be a str, got an int"),
        ("Mimetypes.init(5)", "#init expects a collection, got an int"),
        ("Mimetypes.init([5])", "#init expects a str or a path, got an int"),
        (
            "Mimetypes.read_mime_types(5)",
            "#read_mime_types expects a str or a path, got an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert f"TypeError: {message}" in _refusal(send)
