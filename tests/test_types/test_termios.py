import termios

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.termios_ import Termios

_TERMINAL = "master, terminal = Os.openpty()\nmode = Termios.tcgetattr(terminal)\n"


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(_TERMINAL + source)
    return str(exc_info.value)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(_TERMINAL + source)
    return capsys.readouterr().out


def test_termios_mirrors_every_public_name_of_python_s_module() -> None:
    assert {n for n in vars(Termios) if is_message(n)} == {
        n for n in dir(termios) if is_message(n)
    }


def test_a_change_is_the_terminal_s_once_it_is_set(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "mode.at_put(3, mode.at(3) & Termios.ECHO.bit_invert())\n"
        "mode.at(6).at_put(Termios.VMIN, 7)\n"
        "(Termios.tcgetattr(terminal) == mode).print()\n"
        "Termios.tcsetattr(terminal, Termios.TCSANOW, mode)\n"
        "now = Termios.tcgetattr(terminal)\n"
        "(now.at(3) & Termios.ECHO, now.at(6).at(Termios.VMIN)).print()\n"
    )
    assert _printed(source, capsys) == "False\n0 b'\\x07'\n"


def test_a_terminal_is_what_answers_fileno(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Screen:\n"
        "    def fileno(self):\n"
        "        return terminal\n"
        'file = Os.fdopen(terminal, "r+b", buffering=0)\n'
        "[terminal, file, Screen()].map(Termios.tcgetattr)"
        ".all(lambda each: each == mode).print()\n"
    )
    assert _printed(source, capsys) == "True\n"


def test_an_error_of_the_program_s_fileno_goes_on_as_raised() -> None:
    source = (
        "class Broken:\n"
        "    def fileno(self):\n"
        '        KeyError.raise_("gone")\n'
        "Termios.tcgetattr(Broken())"
    )
    assert "KeyError: gone" in _refusal(source)


def test_a_terminal_s_refusal_is_a_termios_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "Try(lambda: Termios.tcgetattr(Os.pipe().at(0))).except_("
        "Termios.error, lambda e: (e.args.at(0) == Errno.ENOTTY, "
        "e.is_instance(OSError)).print()).run()"
    )
    assert _printed(source, capsys) == "True False\n"


@pytest.mark.parametrize(
    ("source", "said"),
    [
        ("Termios()", "Termios has no instances — send its functions to the class, as in Termios.tcgetattr(Sys.stdin)"),
        ('Termios.tcgetattr("x")', "#tcgetattr cannot take a str"),
        ("Termios.tcgetattr(-1)", "file descriptor cannot be a negative integer (-1)"),
        ("Termios.tcsetattr(terminal, 0, (1,))", "#tcsetattr's attributes must be a list of 7, as #tcgetattr answers"),
        ("Termios.tcsetattr(terminal, 0, mode.slice(0, 6) + [[1]])", f"#tcsetattr's attributes must hold at 6 the list of {termios.NCCS} control characters #tcgetattr answers"),
        ('Termios.tcsetattr(terminal, 0, mode.slice(0, 6) + [["no"] * Termios.NCCS])', "#tcsetattr's control characters must be ints or bytes of length 1"),
        ("Termios.tcsetwinsize(terminal, (1, 2, 3))", "#tcsetwinsize's winsize must be two ints, the rows and the columns"),
    ],
)  # fmt: skip
def test_a_refusal_is_poop_s(source: str, said: str) -> None:
    assert said in _refusal(source)
