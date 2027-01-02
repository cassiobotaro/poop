import tty

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.tty_ import Tty

_TERMINAL = "master, terminal = Os.openpty()\nmode = Termios.tcgetattr(terminal)\n"


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(_TERMINAL + source)
    return str(exc_info.value)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(_TERMINAL + source)
    return capsys.readouterr().out


def test_tty_mirrors_every_public_name_of_python_s_module() -> None:
    assert {n for n in vars(Tty) if is_message(n)} == {
        n for n in dir(tty) if is_message(n)
    }


@pytest.mark.parametrize("message", ["setcbreak", "setraw"])
def test_a_key_is_read_as_it_is_typed_and_the_mode_put_back(
    message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f"before = Tty.{message}(terminal)\n"
        'Os.write(master, b"k")\n'
        "Os.read(terminal, 1).print()\n"
        "Termios.tcsetattr(terminal, Termios.TCSADRAIN, before)\n"
        "(before == mode, Termios.tcgetattr(terminal) == mode).print()\n"
    )
    assert _printed(source, capsys) == "b'k'\nTrue True\n"


def test_a_mode_is_changed_in_place_and_its_characters_left(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "chars = mode.at(Tty.CC)\n"
        "chars.at_put(Termios.VMIN, 9)\n"
        "Tty.cfmakeraw(mode).print()\n"
        "(mode.at(Tty.LFLAG) & Termios.ECHO).print()\n"
        "(mode.at(Tty.CC).at(Termios.VMIN), chars.at(Termios.VMIN)).print()\n"
    )
    assert _printed(source, capsys) == "None\n0\n1 9\n"


@pytest.mark.parametrize(
    ("source", "said"),
    [
        ("Tty()", "Tty has no instances — send its functions to the class, as in Tty.setcbreak(Sys.stdin)"),
        ("Tty.cfmakeraw(5)", "#cfmakeraw's mode must be a list, as Termios.tcgetattr answers, got an int"),
        ("Tty.cfmakecbreak([1])", "#cfmakecbreak's mode must hold the 7 attributes Termios.tcgetattr answers"),
        ('Tty.setraw("x")', "#setraw cannot take a str and an int"),
        ("Tty.setcbreak(Os.pipe().at(0))", "Inappropriate ioctl for device"),
    ],
)  # fmt: skip
def test_a_refusal_is_poop_s(source: str, said: str) -> None:
    assert said in _refusal(source)
