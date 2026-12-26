import shelve
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.shelve_ import Shelve

if TYPE_CHECKING:
    from pathlib import Path

# Subclasses over a mapping POOP does not hand out, or `open` again
# (ADR 169).
_LEFT_OUT = {"BsdDbShelf", "DbfilenameShelf"}

_POINT = """
class Point(object):
    def __init__(self, x):
        self.x = x
"""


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


@pytest.fixture
def shelf(tmp_path: Path) -> str:
    """A shelf holding `n`, 1, and `xs`, [1, 2], opened as `db`."""
    path = str(tmp_path / "shelf")
    with shelve.open(path, "n") as db:  # noqa: S301 — the test writes it
        db["n"] = 1
        db["xs"] = [1, 2]
    return f"db = Shelve.open({path!r})\n"


def test_shelve_mirrors_shelve_s_all_but_the_two_subclasses() -> None:
    mirrored = {name for name in vars(Shelve) if is_message(name)}
    assert mirrored == set(shelve.__all__) - _LEFT_OUT


def test_shelve_is_named_shelve(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Shelve.name().print()", capsys) == "Shelve\n"


def test_shelve_has_no_instances() -> None:
    assert (
        "TypeError: Shelve has no instances — send its functions to the "
        'class, as in Shelve.open("cache")'
    ) in _refusal("Shelve()")


def test_a_shelf_has_no_constructor() -> None:
    assert (
        'Shelf has no constructor — Shelve opens one, as in Shelve.open("cache")'
    ) in _refusal("Shelve.Shelf()")


def test_shelve_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Shelve = 1")


def test_a_shelf_reads_what_python_wrote(
    shelf: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        _printed(
            shelf + "db.at('xs').repr().print()\ndb.at('n').print()\n"
            "db.keys().repr().print()\ndb.len().print()\ndb.close()",
            capsys,
        )
        == "[1, 2]\n1\n['n', 'xs']\n2\n"
    )


def test_a_program_instance_is_kept_on_a_shelf(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "points")
    assert (
        _printed(
            _POINT + f"With(lambda: Shelve.open({path!r}, 'n')).do(lambda db: "
            "db.at_put('p', Point(3)))\n"
            f"With(lambda: Shelve.open({path!r}, 'r')).do(lambda db: "
            "db.at('p').x.print())",
            capsys,
        )
        == "3\n"
    )


def test_at_put_answers_the_value(
    shelf: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        _printed(
            shelf + "db.at_put('k', 'v').print()\ndb.at('k').print()\ndb.close()",
            capsys,
        )
        == "v\nv\n"
    )


def test_writeback_writes_a_changed_value_on_close(
    shelf: str, capsys: pytest.CaptureFixture[str]
) -> None:
    opened = shelf.replace(")\n", ", writeback=True)\n")
    assert (
        _printed(
            opened
            + "db.at('xs').append(3)\ndb.sync().print()\ndb.close()\n"
            + shelf
            + "db.at('xs').repr().print()\ndb.close()",
            capsys,
        )
        == "None\n[1, 2, 3]\n"
    )


def test_includes_get_and_setdefault(
    shelf: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        _printed(
            shelf + "db.includes('n').print()\ndb.includes('z').print()\n"
            "db.get('n').print()\ndb.get('z').print()\ndb.get('z', 0).print()\n"
            "db.setdefault('n', 5).print()\ndb.setdefault('z', 5).print()\n"
            "db.setdefault('w').print()\ndb.at('z').print()\ndb.close()",
            capsys,
        )
        == "True\nFalse\n1\nNone\n0\n1\n5\nNone\n5\n"
    )


def test_pop_popitem_and_clear(shelf: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _printed(
            shelf + "db.pop('n').print()\ndb.pop('n', 0).print()\n"
            "db.pop('n', None).print()\n"
            "db.popitem().repr().print()\ndb.len().print()\n"
            "db.at_put('a', 1)\ndb.clear().print()\ndb.len().print()\ndb.close()",
            capsys,
        )
        == "1\n0\nNone\n('xs', [1, 2])\n0\nNone\n0\n"
    )


def test_values_and_items(shelf: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _printed(
            shelf + "db.values().repr().print()\ndb.items().repr().print()\ndb.close()",
            capsys,
        )
        == "[1, [1, 2]]\n[('n', 1), ('xs', [1, 2])]\n"
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("db.at('z')", "Shelf has no key 'z'"),
        ("db.pop('z')", "Shelf has no key 'z'"),
    ],
)
def test_a_missing_key_is_a_key_error(
    shelf: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        _printed(
            shelf
            + f"Try(lambda: {send}).except_(KeyError, lambda e: e.message().print())"
            ".run()\ndb.close()",
            capsys,
        )
        == f"{sentence}\n"
    )


def test_popitem_of_an_empty_shelf_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "empty")
    assert (
        _caught(
            "KeyError",
            f"With(lambda: Shelve.open({path!r}, 'n')).do(lambda db: db.popitem())",
            capsys,
        )
        == "Shelf has no element to remove — it is empty\n"
    )


def test_a_closed_shelf_refuses_a_read(
    shelf: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        _printed(
            shelf + "db.close().print()\n"
            "Try(lambda: db.at('n')).except_(ValueError, lambda e: e.message().print())"
            ".run()",
            capsys,
        )
        == "None\ninvalid operation on closed shelf\n"
    )


def test_a_shelf_refuses_a_value_no_poop_type_twins(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "unsafe")
    with shelve.open(path, "n") as db:  # noqa: S301 — the test writes it
        db["f"] = print
    assert _caught(
        "Pickle.UnpicklingError",
        f"With(lambda: Shelve.open({path!r})).do(lambda db: db.at('f'))",
        capsys,
    ) == (
        "cannot load a builtin_function_or_method — only POOP's values and the "
        "program's own classes are loaded\n"
    )


def test_a_shelf_refuses_to_keep_a_block(
    shelf: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(
        shelf + "Try(lambda: db.at_put('f', lambda: 1)).except_(Pickle.PicklingError, "
        "lambda e: e.message().print()).run()\ndb.close()",
        capsys,
    ) == (
        "cannot pickle a block — only POOP's values and the program's own "
        "classes are pickled\n"
    )


def test_a_read_only_shelf_refuses_a_write(
    shelf: str, capsys: pytest.CaptureFixture[str]
) -> None:
    opened = shelf.replace(")\n", ", 'r')\n")
    assert "readonly" in _printed(
        opened + "Try(lambda: db.at_put('k', 1)).except_(Dbm.error, "
        "lambda e: e.message().print()).run()\ndb.close()",
        capsys,
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Shelve.open(1)", "#open expects a str or a path, got an int"),
        ("Shelve.open('x', 1)", "#open's flag must be a str, got an int"),
        ("Shelve.open('x', 'c', 'p')", "#open's protocol must be an int, got a str"),
        (
            "Shelve.open('x', 'c', None, 'yes')",
            "#open's writeback must be a bool, got a str",
        ),
    ],
)
def test_a_wrong_argument_is_refused_in_poop_s_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("TypeError", send, capsys) == f"{sentence}\n"


def test_a_key_must_be_text(shelf: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _printed(
            shelf
            + "Try(lambda: db.at(1)).except_(TypeError, lambda e: e.message().print())"
            ".run()\ndb.close()",
            capsys,
        )
        == "#at's key must be a str, got an int\n"
    )


def test_a_shelf_prints_its_kind(
    shelf: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(shelf + "db.print()\ndb.close()", capsys) == "<Shelf>\n"


def test_shelve_error_descends_from_exception(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _printed("Shelve.ShelveError.superclass().name().print()", capsys)
        == "Exception\n"
    )


def test_a_shelf_takes_many_entries_and_gives_back_its_disk(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    Interpreter().run_source(f"""
db = Shelve.open({str(tmp_path / "db")!r})
db.update({{"a": 1}})
db.update([("b", 2)], c=3)
db.pop("a")
db.reorganize()
db.items().sorted().repr().print()
db.close()
""")
    assert capsys.readouterr().out == "[('b', 2), ('c', 3)]\n"
