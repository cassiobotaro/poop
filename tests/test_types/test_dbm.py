import dbm
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.dbm_ import Dbm

if TYPE_CHECKING:
    import pathlib


@pytest.fixture(autouse=True)
def _in(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    with dbm.open(str(tmp_path / "cache"), "n") as db:
        db["a"] = "1"
        db["b"] = "2"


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


def test_dbm_mirrors_every_name_of_dbm_s_all() -> None:
    mirrored = {name for name in vars(Dbm) if is_message(name)}
    assert mirrored == set(dbm.__all__)


def test_dbm_is_named_dbm(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Dbm.name().print()", capsys) == "Dbm\n"


def test_dbm_has_no_instances() -> None:
    assert (
        "TypeError: Dbm has no instances — send its functions to the class, "
        'as in Dbm.open("cache", "c")'
    ) in _refusal("Dbm()")


def test_dbm_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Dbm = 1")


def test_a_database_is_read(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
db = Dbm.open(Path("cache"))
db.at("a").print()
db.at(b"b").print()
db.keys().sorted().repr().print()
db.values().sorted().repr().print()
db.items().sorted().repr().print()
db.includes("a").print()
db.includes(bytearray(b"z")).print()
db.get("z").print()
db.get("z", 5).print()
db.get("a").print()
db.len().print()
db.print()
db.close().print()
Dbm.whichdb("cache").print()
Dbm.whichdb(Path("nope")).print()
"""
    assert _printed(source, capsys) == (
        "b'1'\nb'2'\n[b'a', b'b']\n[b'1', b'2']\n[(b'a', b'1'), (b'b', b'2')]\n"
        f"True\nFalse\nNone\n5\nb'1'\n2\n<Database>\nNone\n{dbm.whichdb('cache')}\n"
        "None\n"
    )


def test_a_database_is_written(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
With(lambda: Dbm.open("new", "c", 0o600)).do(lambda db: [
    db.at_put("k", "v").print(),
    db.at_put(b"n", b"1"),
    db.setdefault("k", "other").print(),
    db.setdefault("d").print(),
    db.setdefault("e", b"x").print(),
    db.pop("d").print(),
    db.pop("d", None).print(),
    db.pop("d", 0).print(),
    db.popitem().len().print(),
    db.len().print(),
])
db = Dbm.open("new", "w")
db.keys().len().print()
db.clear().print()
db.len().print()
db.close()
"""
    assert _printed(source, capsys) == (
        "v\nb'v'\nb''\nb'x'\nb''\nNone\n0\n2\n2\n2\nNone\n0\n"
    )


def test_dbm_s_failures_keep_their_sentences(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _caught("Dbm.error", 'Dbm.open("nope")', capsys) == (
        "db file doesn't exist; use 'c' or 'n' flag to create a new db\n"
    )
    assert _caught(
        "Dbm.error",
        'With(lambda: Dbm.open("cache")).do(lambda db: db.at_put("x", "y"))',
        capsys,
    ) == ("attempt to write a readonly database\n")
    assert _caught(
        "KeyError", 'With(lambda: Dbm.open("cache")).do(lambda db: db.at("x"))', capsys
    ) == ("Database has no key b'x'\n")
    assert _caught(
        "KeyError", 'With(lambda: Dbm.open("cache")).do(lambda db: db.pop("x"))', capsys
    ) == ("Database has no key b'x'\n")
    assert _caught("ValueError", 'Dbm.open("cache", "q")', capsys).startswith(
        "Flag must be one of"
    )


def test_an_empty_database_has_nothing_to_pop(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = 'With(lambda: Dbm.open("empty", "n")).do(lambda db: db.popitem())'
    assert _caught("KeyError", source, capsys) == (
        "Database has no element to remove — it is empty\n"
    )


def test_a_closed_database_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'db = Dbm.open("cache")\ndb.close()\nTry(lambda: db.at("a")).except_(Dbm.error, lambda e: e.message().print()).run()'
    assert _printed(source, capsys) == "DBM object has already been closed\n"


def test_a_database_is_no_constructor() -> None:
    assert "Database has no constructor" in _refusal(
        'With(lambda: Dbm.open("cache")).do(lambda db: db.class_()())'
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Dbm.open(5)", "#open expects a str or a path, got an int"),
        ('Dbm.open("cache", 5)', "#open's flag must be a str, got an int"),
        ('Dbm.open("cache", "r", "x")', "#open's mode must be an int, got a str"),
        ("Dbm.whichdb(5)", "#whichdb expects a str or a path, got an int"),
        (
            'With(lambda: Dbm.open("cache")).do(lambda db: db.at(5))',
            "#at's key must be a str or bytes, got an int",
        ),
        (
            'With(lambda: Dbm.open("cache", "w")).do(lambda db: db.at_put("a", 5))',
            "#at_put's value must be a str or bytes, got an int",
        ),
        (
            'With(lambda: Dbm.open("cache")).do(lambda db: db.get(None))',
            "#get's key must be a str or bytes, got a NoneType",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)
