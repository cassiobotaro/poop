import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


@pytest.mark.parametrize("name", ["exit", "quit"])
def test_exit_and_quit_say_how_they_are_used(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        _printed(f"{name}.print()", capsys)
        == f"Use {name}() or Ctrl-D (i.e. EOF) to exit\n"
    )


@pytest.mark.parametrize(
    ("call", "code"),
    [
        ("exit()", None),
        ("exit(3)", 3),
        ("quit('bye')", "bye"),
        ("exit(None)", None),
        ("exit(code=2)", 2),
    ],
)
def test_exit_raises_system_exit_with_its_code(call: str, code: object) -> None:
    with pytest.raises(SystemExit) as exc_info:
        Interpreter().run_source(call)
    assert exc_info.value.code == code
    assert type(exc_info.value.code) is type(code)


def test_a_raised_system_exit_leaves_with_a_native_code() -> None:
    with pytest.raises(SystemExit) as exc_info:
        Interpreter().run_source("SystemExit.raise_(4)")
    assert type(exc_info.value.code) is int
    assert exc_info.value.code == 4


def test_a_try_catches_system_exit_and_reads_its_code(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _printed(
            "Try(lambda: exit(3)).except_(SystemExit, "
            "lambda e: e.code.print()).run()\n"
            "Try(lambda: quit()).except_(SystemExit, "
            "lambda e: e.kind().name().print()).run()",
            capsys,
        )
        == "3\nSystemExit\n"
    )


def test_system_exit_is_no_exception(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "SystemExit.is_subclass(Exception).print()\n"
        "Try(lambda: exit(1)).except_(Exception, lambda e: 'caught'.print())"
        ".finally_(lambda: 'cleanup'.print())"
    )
    with pytest.raises(SystemExit):
        Interpreter().run_source(source)
    assert capsys.readouterr().out == "False\ncleanup\n"


def test_exit_can_be_rebound_as_in_python(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("exit = 4\nexit.print()", capsys) == "4\n"


def test_exit_is_no_longer_refused() -> None:
    assert Interpreter().validate_all("x = exit\nexit()\nquit()") == []


def test_an_argparse_usage_error_is_caught_as_system_exit(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "p = Argparse.ArgumentParser(prog='p')\n"
        "p.add_argument('n')\n"
        "Try(lambda: p.parse_args([])).except_(SystemExit, "
        "lambda e: e.code.print()).run()"
    )
    assert _printed(source, capsys) == "2\n"


@pytest.mark.parametrize(
    ("call", "sentence"),
    [
        (
            "exit(1, 2)",
            "exit() takes from 0 to 1 positional arguments but 2 were given",
        ),
        ("quit(x=1)", "quit() got an unexpected keyword argument 'x'"),
    ],
)
def test_exit_takes_one_code_at_most(call: str, sentence: str) -> None:
    with pytest.raises(ExecutionError, match=r"TypeError: ") as exc_info:
        Interpreter().run_source(call)
    assert sentence in str(exc_info.value)
