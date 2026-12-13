import atexit
import subprocess
import sys
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types import atexit_
from poop.types._selectors import is_message
from poop.types.atexit_ import Atexit, run_exit_handlers

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path


@pytest.fixture(autouse=True)
def _no_handler_outlives_a_test() -> Iterator[None]:
    yield
    atexit_._handlers.clear()


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    run_exit_handlers()
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_atexit_mirrors_register_and_unregister() -> None:
    mirrored = {name for name in vars(Atexit) if is_message(name)}
    public = {name for name in vars(atexit) if not name.startswith("_")}
    assert mirrored == public == {"register", "unregister"}


def test_atexit_is_named_atexit(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Atexit.name().print()", capsys) == "Atexit\n"


def test_atexit_has_no_instances() -> None:
    assert (
        "TypeError: Atexit has no instances — send its functions to the class, "
        'as in Atexit.register(lambda: "bye".print())'
    ) in _refusal("Atexit()")


def test_atexit_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Atexit = 1")


def test_handlers_run_after_the_program_last_first(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Atexit.register(lambda: "first registered".print())
Atexit.register(lambda: "last registered".print())
"main".print()
"""
    assert _printed(source, capsys) == "main\nlast registered\nfirst registered\n"


def test_a_handler_is_called_with_its_arguments(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Atexit.register(lambda who, greeting: (greeting + " " + who).print(), "Ana", greeting="bye")
"""
    assert _printed(source, capsys) == "bye Ana\n"


def test_register_answers_the_handler(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
f = lambda: "bye".print()
Atexit.register(f).is_identical(f).print()
"""
    assert _printed(source, capsys) == "True\nbye\n"


def test_unregister_drops_every_registration(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
f = lambda: "never".print()
Atexit.register(f)
Atexit.register(lambda: "kept".print())
Atexit.register(f)
Atexit.unregister(f).print()
Atexit.unregister(lambda: 1)
"""
    assert _printed(source, capsys) == "None\nkept\n"


def test_handlers_run_once(capsys: pytest.CaptureFixture[str]) -> None:
    _printed('Atexit.register(lambda: "bye".print())', capsys)
    run_exit_handlers()
    assert capsys.readouterr().out == ""


def test_a_failing_handler_is_reported_and_the_others_run(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Atexit.register(lambda: "still runs".print())
Atexit.register(lambda: ValueError.raise_("boom"))
"""
    Interpreter().run_source(source)
    run_exit_handlers()
    out, err = capsys.readouterr()
    assert out == "still runs\n"
    assert err == "Exception ignored in an Atexit handler: ValueError: boom\n"


@pytest.mark.parametrize(
    ("raising", "report"),
    [
        ("exit(3)", "SystemExit: 3"),
        ("SystemExit.raise_(4)", "SystemExit: 4"),
        ('exit("bye")', "SystemExit: bye"),
    ],
)
def test_an_exit_in_a_handler_is_reported_and_the_others_run(
    raising: str, report: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
Atexit.register(lambda: "still runs".print())
Atexit.register(lambda: {raising})
"""
    Interpreter().run_source(source)
    run_exit_handlers()
    out, err = capsys.readouterr()
    assert out == "still runs\n"
    assert err == f"Exception ignored in an Atexit handler: {report}\n"


def test_an_exit_in_a_handler_leaves_the_status(tmp_path: Path) -> None:
    program = tmp_path / "bye.py"
    program.write_text(
        'Atexit.register(lambda: "first".print())\nAtexit.register(lambda: exit(3))\n'
    )
    done = subprocess.run(  # noqa: S603 — this interpreter, on a file the test wrote
        [sys.executable, "-m", "poop", str(program)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert (done.returncode, done.stdout) == (0, "first\n")
    assert done.stderr == "Exception ignored in an Atexit handler: SystemExit: 3\n"


def test_handlers_run_when_the_interpreter_exits(tmp_path: Path) -> None:
    program = tmp_path / "bye.py"
    program.write_text('Atexit.register(lambda: "bye".print())\n1 / 0\n')
    done = subprocess.run(  # noqa: S603 — this interpreter, on a file the test wrote
        [sys.executable, "-m", "poop", str(program)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert done.stdout == "bye\n"
    assert done.stderr.rstrip().endswith("ZeroDivisionError: division by zero")


def test_a_handler_that_is_not_a_block_is_refused() -> None:
    assert (
        "TypeError: #register expects a block, got an int — write .register(lambda: …)"
        in _refusal("Atexit.register(5)")
    )
