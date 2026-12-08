import tomllib
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.tomllib_ import Tomllib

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


def test_tomllib_mirrors_every_name_of_tomllib_s_all() -> None:
    mirrored = {name for name in vars(Tomllib) if is_message(name)}
    assert mirrored == set(tomllib.__all__)


def test_tomllib_is_named_tomllib(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Tomllib.name().print()", capsys) == "Tomllib\n"


def test_tomllib_has_no_instances() -> None:
    assert (
        "TypeError: Tomllib has no instances — send its functions to the "
        "class, as in Tomllib.loads('a = 1')"
    ) in _refusal("Tomllib()")


def test_tomllib_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Tomllib = 1")


_DOC = '''"""
title = "POOP"
[owner]
born = 1979-05-27
seen = 2026-12-08T10:30:00Z
alarm = 07:30:00
local = 2026-12-08T10:30:00
[[servers]]
ports = [8000, 8001]
ratio = 0.5
on = true
"""'''


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("config.class_name()", "dict"),
        ('config.at("title")', "POOP"),
        ('config.at("owner").class_name()', "dict"),
        ('config.at("owner").at("born").class_name()', "Date"),
        ('config.at("owner").at("seen")', "2026-12-08 10:30:00+00:00"),
        ('config.at("owner").at("alarm").class_name()', "Time"),
        ('config.at("owner").at("local").class_name()', "DateTime"),
        ('config.at("servers").at(0).at("ports")', "8000 8001"),
        ('config.at("servers").at(0).at("ratio").class_name()', "float"),
        ('config.at("servers").at(0).at("on")', "True"),
    ],
)
def test_loads_answers_poop_values(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"config = Tomllib.loads({_DOC})\n({send}).print()"
    assert _printed(source, capsys) == f"{printed}\n"


def test_parse_float_receives_the_text(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Tomllib.loads("x = 0.1", parse_float=lambda t: Decimal(t)).repr().print()'
    assert _printed(source, capsys) == "{'x': Decimal('0.1')}\n"


def test_load_reads_a_binary_file(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "config.toml"
    target.write_text('name = "poop"\nsize = 1.5\n')
    source = (
        f'With(lambda: Path({str(target)!r}).open("rb"))'
        ".do(lambda f: Tomllib.load(f, parse_float=lambda t: t).repr().print())"
    )
    assert _printed(source, capsys) == "{'name': 'poop', 'size': '1.5'}\n"


def test_load_refuses_a_text_file(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "config.toml"
    target.write_text("a = 1\n")
    send = f"Tomllib.load(Path({str(target)!r}).open())"
    assert _caught("TypeError", send, capsys) == (
        '#load expects a file opened in binary mode, as in Path("config.toml")'
        '.open("rb"), got a text file\n'
    )


def test_load_refuses_a_closed_file(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "config.toml"
    target.write_text("a = 1\n")
    source = f'f = Path({str(target)!r}).open("rb")\nf.close()\n'
    out = _printed(
        source + "Try(lambda: Tomllib.load(f)).except_(ValueError, "
        "lambda e: e.message().print()).run()",
        capsys,
    )
    assert out == "read of closed file\n"


@pytest.mark.parametrize("kind", ["Tomllib.TOMLDecodeError", "ValueError"])
def test_a_bad_document_raises_toml_decode_error(
    kind: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, 'Tomllib.loads("a b")', capsys) == (
        "Expected '=' after a key in a key/value pair (at line 1, column 3)\n"
    )


def test_toml_decode_error_is_named_as_python_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Try(lambda: Tomllib.loads("a b")).except_(ValueError, '
        "lambda e: e.class_name().print()).run()"
    )
    assert _printed(source, capsys) == "TOMLDecodeError\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ('Tomllib.loads(b"a = 1")', "#loads expects a str, got a bytes"),
        (
            "Tomllib.load(1)",
            '#load expects a file opened in binary mode, as in Path("config.toml").open("rb"), got an int',
        ),
        (
            'Tomllib.loads("x = 1.5", parse_float=3)',
            "#loads expects a block as its parse_float, got an int — "
            "write .loads(parse_float=lambda text: …)",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("TypeError", send, capsys) == f"{sentence}\n"
