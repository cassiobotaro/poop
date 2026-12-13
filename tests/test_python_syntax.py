"""Python syntax POOP once refused and now runs as Python does."""

import pytest

from poop.errors import ValidationError
from poop.interpreter import Interpreter


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def test_a_walrus_binds_and_answers_the_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "(n := 10).print()\n(n + 1).print()\n"
    assert _printed(source, capsys) == "10\n11\n"


def test_a_walrus_in_a_block_binds_a_name_of_the_block(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "f = lambda x: (y := x * 2) + y\nf(3).print()\n"
    assert _printed(source, capsys) == "12\n"


def test_a_walrus_cannot_rebind_a_poop_name() -> None:
    with pytest.raises(ValidationError, match="POOP builtin name"):
        Interpreter().run_source("(Object := 5)")
