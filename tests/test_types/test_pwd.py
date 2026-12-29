import pwd

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.pwd_ import Pwd


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_pwd_mirrors_every_public_name_of_python_s_module() -> None:
    assert {n for n in vars(Pwd) if is_message(n)} == {
        n for n in dir(pwd) if is_message(n)
    }


def test_an_entry_reads_by_name_and_by_position(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'root = Pwd.getpwnam("root")\n(root.pw_uid, root.at(2), root.len()).print()'
    )
    assert capsys.readouterr().out == "0 0 7\n"


@pytest.mark.parametrize(
    ("source", "said"),
    [
        ("Pwd()", 'Pwd has no instances — send its functions to the class, as in Pwd.getpwnam("root")'),
        ('Pwd.getpwnam("no such")', "getpwnam(): name not found: 'no such'"),
        ("Pwd.getpwnam(1)", "#getpwnam cannot take an int"),
        ('Pwd.getpwuid("0")', "#getpwuid cannot take a str"),
    ],
)  # fmt: skip
def test_a_refusal_is_poop_s(source: str, said: str) -> None:
    assert said in _refusal(source)
