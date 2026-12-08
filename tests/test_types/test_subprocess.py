import subprocess
import sys
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.subprocess_ import Subprocess

if TYPE_CHECKING:
    import pathlib

# The names of `subprocess.__all__` that `Subprocess` does not answer, and
# why: `Popen` and its three constants hand a program the pipes, `call` and
# `check_call` are `run` under older names, and `getoutput` and
# `getstatusoutput` read a line through the shell (ADR 277).
_LEFT_OUT = {
    "Popen",
    "PIPE",
    "STDOUT",
    "DEVNULL",
    "call",
    "check_call",
    "getoutput",
    "getstatusoutput",
}

# The child every test runs: this interpreter, so the suite needs no program
# the machine may lack.
_PYTHON = repr(sys.executable)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _child(code: str) -> str:
    """The words that run `code` in a child Python, as POOP source."""
    return f"[{_PYTHON}, '-c', {code!r}]"


def test_subprocess_mirrors_every_name_it_does_not_leave_out() -> None:
    mirrored = {name for name in vars(Subprocess) if is_message(name)}
    assert mirrored == set(subprocess.__all__) - _LEFT_OUT
    assert set(subprocess.__all__) >= _LEFT_OUT


def test_subprocess_is_named_subprocess(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Subprocess.name().print()", capsys) == "Subprocess\n"


def test_subprocess_has_no_instances() -> None:
    assert (
        "TypeError: Subprocess has no instances — send its functions to the "
        'class, as in Subprocess.run(["ls", "-l"])'
    ) in _refusal("Subprocess()")


def test_subprocess_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Subprocess = 1")


def test_run_answers_a_completed_process(capsys: pytest.CaptureFixture[str]) -> None:
    words = _child("import sys; print('out'); print('err', file=sys.stderr); exit(3)")
    source = f"""
done = Subprocess.run({words}, capture_output=True)
done.returncode.print()
done.stdout.repr().print()
done.stderr.repr().print()
done.args.len().print()
done.class_name().print()
"""
    assert _printed(source, capsys) == (
        "3\nb'out\\n'\nb'err\\n'\n3\nCompletedProcess\n"
    )


def test_text_answers_strs_and_takes_a_str_input(
    capsys: pytest.CaptureFixture[str],
) -> None:
    words = _child("import sys; print(sys.stdin.read().upper())")
    source = f"""
done = Subprocess.run({words}, input="poop", capture_output=True, text=True)
done.stdout.strip().print()
done.stdout.class_name().print()
"""
    assert _printed(source, capsys) == "POOP\nstr\n"


def test_output_not_captured_goes_where_the_program_s_goes(
    capfd: pytest.CaptureFixture[str],
) -> None:
    words = _child("print('child')")
    Interpreter().run_source(
        f'"before".print()\nSubprocess.run({words}).stdout.print()\n"after".print()'
    )
    assert capfd.readouterr().out == "before\nchild\nNone\nafter\n"


def test_a_completed_process_shows_its_fields(
    capsys: pytest.CaptureFixture[str],
) -> None:
    words = _child("print('hi')")
    source = f"""
Subprocess.run({words}, capture_output=True).stdout.print()
Subprocess.CompletedProcess(["x"], 0).print()
Subprocess.CompletedProcess(["x"], 1, b"o", b"e").repr().print()
"""
    assert _printed(source, capsys) == (
        "b'hi\\n'\n"
        "CompletedProcess(args=['x'], returncode=0)\n"
        "CompletedProcess(args=['x'], returncode=1, stdout=b'o', stderr=b'e')\n"
    )


def test_check_returncode(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Subprocess.CompletedProcess(["x"], 0).check_returncode().print()
Try(lambda: Subprocess.CompletedProcess(["x"], 2, b"o").check_returncode()).except_(
    Subprocess.CalledProcessError, lambda e: (e.returncode.print(), e.stdout.print())
).run()
"""
    assert _printed(source, capsys) == "None\n2\nb'o'\n"


def test_check_raises_called_process_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    words = _child("import sys; print('o'); sys.exit(4)")
    source = f"""
Try(lambda: Subprocess.run({words}, check=True, capture_output=True)).except_(
    Subprocess.CalledProcessError, lambda e: (
        e.returncode.print(),
        e.output.print(),
        e.stdout.print(),
        e.stderr.print(),
        e.cmd.len().print(),
        e.kind().name().print(),
    )
).run()
"""
    assert (
        _printed(source, capsys) == "4\nb'o\\n'\nb'o\\n'\nb''\n3\nCalledProcessError\n"
    )


def test_called_process_error_reads_as_python_s() -> None:
    # CPython's own sentence, which 3.15.2 words without the quotes the betas
    # put around the command.
    words = _child("exit(1)")
    sentence = _refusal(f"Subprocess.run({words}, check=True)")
    native = subprocess.CalledProcessError(1, [sys.executable, "-c", "exit(1)"])
    assert f"CalledProcessError: {native}" in sentence


def test_check_output_answers_the_output(capsys: pytest.CaptureFixture[str]) -> None:
    words = _child("import sys; print(sys.stdin.read()[::-1])")
    source = f"""
Subprocess.check_output({words}, input=b"abc").print()
Subprocess.check_output({words}, input="abc", text=True).strip().print()
"""
    assert _printed(source, capsys) == "b'cba\\n'\ncba\n"


def test_check_output_raises_on_a_failure(capsys: pytest.CaptureFixture[str]) -> None:
    words = _child("print('partial'); exit(2)")
    source = f"""
Try(lambda: Subprocess.check_output({words}, text=True)).except_(
    Subprocess.SubprocessError, lambda e: (e.returncode.print(), e.output.print())
).run()
"""
    assert _printed(source, capsys) == "2\npartial\n\n"


def test_a_timeout_raises_timeout_expired(capsys: pytest.CaptureFixture[str]) -> None:
    words = _child("import time; time.sleep(5)")
    source = f"""
Try(lambda: Subprocess.run({words}, timeout=0.2)).except_(
    Subprocess.TimeoutExpired, lambda e: (
        e.timeout.print(), e.cmd.len().print(), e.stdout.print(), e.stderr.print()
    )
).run()
Try(lambda: Subprocess.check_output({words}, timeout=0.2)).except_(
    Subprocess.SubprocessError, lambda e: e.kind().name().print()
).run()
"""
    assert _printed(source, capsys) == "0.2\n3\nNone\nNone\nTimeoutExpired\n"
    sentence = _refusal(f"Subprocess.run({words}, timeout=0.2)")
    assert "timed out after 0.2 seconds" in sentence


def test_cwd_and_env(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    words = _child("import os; print(os.getcwd()); print(os.environ['POOP_X'])")
    source = f"""
Subprocess.check_output({words}, cwd={str(tmp_path)!r}, env={{"POOP_X": "1"}}, text=True).print()
Subprocess.check_output({words}, cwd=Path({str(tmp_path)!r}), env={{"POOP_X": "2"}}, text=True).print()
"""
    assert _printed(source, capsys) == f"{tmp_path}\n1\n\n{tmp_path}\n2\n\n"


def test_a_path_is_a_word(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    script = tmp_path / "hi.py"
    script.write_text("print('from a path')")
    source = f"""
Subprocess.check_output(({_PYTHON}, Path({str(script)!r})), text=True).print()
"""
    assert _printed(source, capsys) == "from a path\n\n"


def test_a_missing_program_is_file_not_found(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Try(lambda: Subprocess.run(["poop-no-such-program"])).except_(
    OSError, lambda e: e.print()
).run()
"""
    assert _printed(source, capsys) == (
        "FileNotFoundError: No such file or directory: 'poop-no-such-program'\n"
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            'Subprocess.run("ls -l")',
            "#run's args must be a list of strs, got a str — split a command "
            "line with Shlex.split",
        ),
        ("Subprocess.run(1)", "#run's args must be a list of strs, got an int"),
        (
            'Subprocess.check_output(["ls", 1])',
            "#check_output's args must be a list of strs, got an int among them",
        ),
        ("Subprocess.run([])", "#run's args must name a program"),
        (
            'Subprocess.run(["ls"], shell=True)',
            "#run's shell must be False — POOP runs a program from a list of "
            "words, never a line a shell reads",
        ),
        (
            'Subprocess.check_output(["ls"], shell=True)',
            "#check_output's shell must be False",
        ),
        ('Subprocess.run(["ls"], shell=1)', "#run's shell must be a bool, got an int"),
        (
            'Subprocess.run(["cat"], input="x")',
            "#run's input must be a bytes, since text is False, got a str",
        ),
        (
            'Subprocess.run(["cat"], input=b"x", text=True)',
            "#run's input must be a str, since text is True, got a bytes",
        ),
        (
            'Subprocess.run(["ls"], timeout="1")',
            "#run's timeout must be a number, got a str",
        ),
        (
            'Subprocess.run(["ls"], cwd=1)',
            "#run's cwd must be a str or a path, got an int",
        ),
        (
            'Subprocess.run(["ls"], env={"A": 1})',
            "#run's env must be a dict of strs to strs, got a dict",
        ),
        (
            'Subprocess.run(["ls"], check="yes")',
            "#run's check must be a bool, got a str",
        ),
        (
            'Subprocess.CompletedProcess(["x"], "0")',
            "#CompletedProcess's returncode must be an int, got a str",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)
