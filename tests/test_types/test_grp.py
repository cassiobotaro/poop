import grp

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.grp_ import Grp


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_grp_mirrors_every_public_name_of_python_s_module() -> None:
    assert {n for n in vars(Grp) if is_message(n)} == {
        n for n in dir(grp) if is_message(n)
    }


def test_an_entry_reads_by_name_and_by_position(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'root = Grp.getgrnam("root")\n(root.gr_gid, root.at(2), root.len()).print()'
    )
    assert capsys.readouterr().out == "0 0 4\n"


@pytest.mark.parametrize(
    ("source", "said"),
    [
        ("Grp()", 'Grp has no instances — send its functions to the class, as in Grp.getgrnam("root")'),
        ('Grp.getgrnam("no such")', "getgrnam(): name not found: 'no such'"),
        ("Grp.getgrnam(1)", "#getgrnam cannot take an int"),
        ('Grp.getgrgid("0")', "#getgrgid cannot take a str"),
    ],
)  # fmt: skip
def test_a_refusal_is_poop_s(source: str, said: str) -> None:
    assert said in _refusal(source)
