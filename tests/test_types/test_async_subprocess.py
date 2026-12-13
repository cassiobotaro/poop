"""`Async.create_subprocess_exec` and `Async.create_subprocess_shell` (ADR 355)."""

import sys

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter

_MAIN = """
class Main(Object):
    async def main(self):
{body}

Async.run(Main().main())
"""

_PY = sys.executable


def _source(body: str) -> str:
    return _MAIN.replace(
        "{body}", "\n".join(f"        {line}" for line in body.splitlines())
    )


def _printed(body: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(_source(body))
    return capsys.readouterr().out


def _refusal(body: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(_source(body))
    return exc_info.value.message


def test_communicate_answers_what_the_child_wrote(
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = (
        "p = Async.create_subprocess_exec("
        "'cat', stdin=Async.subprocess.PIPE, stdout=Async.subprocess.PIPE).await_()\n"
        "p.returncode.print()\n"
        "p.communicate(b'meow').await_().print()\n"
        "p.returncode.print()"
    )
    assert _printed(body, capsys) == "None\nb'meow' None\n0\n"


def test_a_shell_line_and_its_streams(capsys: pytest.CaptureFixture[str]) -> None:
    body = (
        "p = Async.create_subprocess_shell('echo out; echo err >&2; exit 3', "
        "stdout=Async.subprocess.PIPE, stderr=Async.subprocess.PIPE).await_()\n"
        "p.stdout.readline().await_().print()\n"
        "p.stderr.read().await_().print()\n"
        "p.stdin.print()\n"
        "p.wait().await_().print()"
    )
    assert _printed(body, capsys) == "b'out\\n'\nb'err\\n'\nNone\n3\n"


def test_the_child_s_stdin_is_a_writer(capsys: pytest.CaptureFixture[str]) -> None:
    body = (
        "p = Async.create_subprocess_exec('cat', stdin=Async.subprocess.PIPE, "
        "stdout=Async.subprocess.PIPE).await_()\n"
        "p.stdin.write(b'line\\n')\n"
        "p.stdin.drain().await_()\n"
        "p.stdout.readline().await_().print()\n"
        "p.stdin.close()\n"
        "p.wait().await_().print()\n"
        "p.stdout.print()\n"
        "(p.pid > 0).print()"
    )
    assert _printed(body, capsys) == "b'line\\n'\n0\n<StreamReader>\nTrue\n"


def test_stderr_can_join_stdout(capsys: pytest.CaptureFixture[str]) -> None:
    body = (
        "p = Async.create_subprocess_shell('echo err >&2', "
        "stdout=Async.subprocess.PIPE, stderr=Async.subprocess.STDOUT).await_()\n"
        "p.communicate().await_().print()"
    )
    assert _printed(body, capsys) == "b'err\\n' None\n"


def test_popen_s_keywords_are_taken(
    capsys: pytest.CaptureFixture[str], tmp_path: object
) -> None:
    body = (
        f"p = Async.create_subprocess_exec({_PY!r}, '-c', "
        "'import os; print(os.getcwd(), os.environ[\"POOP_X\"])', "
        f"stdout=Async.subprocess.PIPE, cwd={str(tmp_path)!r}, "
        "env={'POOP_X': 'yes'}).await_()\n"
        "p.communicate().await_().at(0).decode().strip().print()"
    )
    assert _printed(body, capsys) == f"{tmp_path} yes\n"


@pytest.mark.parametrize(
    ("ending", "code"),
    [("p.terminate()", "-15"), ("p.kill()", "-9"), ("p.send_signal(15)", "-15")],
    ids=["terminate", "kill", "send-signal"],
)
def test_a_child_can_be_stopped(
    ending: str, code: str, capsys: pytest.CaptureFixture[str]
) -> None:
    body = (
        "p = Async.create_subprocess_exec('sleep', '30').await_()\n"
        f"{ending}\n"
        "p.wait().await_().print()"
    )
    assert _printed(body, capsys) == f"{code}\n"


def test_a_missing_program_raises_file_not_found_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = (
        "Try(lambda: Async.create_subprocess_exec('no-such-program-poop'))"
        ".except_(FileNotFoundError, lambda e: e.kind().print()).await_()"
    )
    assert _printed(body, capsys) == "FileNotFoundError\n"


def test_a_process_prints_its_pid(capsys: pytest.CaptureFixture[str]) -> None:
    body = (
        "p = Async.create_subprocess_exec('true').await_()\n"
        "p.wait().await_()\n"
        "(str(p) == '<Process ' + str(p.pid) + '>').print()"
    )
    assert _printed(body, capsys) == "True\n"


@pytest.mark.parametrize(
    ("body", "refusal"),
    [
        (
            "Async.create_subprocess_exec()",
            "TypeError: #create_subprocess_exec takes the program to run, got nothing"
            ' — write .create_subprocess_exec("ls", "-l")',
        ),
        (
            "Async.create_subprocess_shell()",
            "TypeError: #create_subprocess_shell takes a command line, got nothing"
            ' — write .create_subprocess_shell("ls -l")',
        ),
        (
            "Async.create_subprocess_exec('ls', 5)",
            "TypeError: #create_subprocess_exec's program and arguments must be strs,"
            " bytes or paths, got an int among them",
        ),
        (
            "Async.create_subprocess_shell(['ls'])",
            "TypeError: #create_subprocess_shell's cmd must be a str or a bytes,"
            " got a list",
        ),
        (
            "Async.create_subprocess_exec('ls', text=True)",
            "ValueError: #create_subprocess_exec's text must be False,"
            " since its pipes carry bytes",
        ),
        (
            "Async.create_subprocess_exec('ls', shell=True)",
            "TypeError: #create_subprocess_exec got an unexpected keyword argument"
            " 'shell'",
        ),
        (
            "Async.create_subprocess_exec('ls', colour=1)",
            "TypeError: #create_subprocess_exec got an unexpected keyword argument"
            " 'colour'",
        ),
        (
            "Async.create_subprocess_exec('ls', stdout='pipe')",
            "TypeError: #create_subprocess_exec's stdout must be none, an int or a"
            " file, got a str",
        ),
        (
            "Async.subprocess.Process()",
            "TypeError: cannot create 'Process' instances — send"
            " #create_subprocess_exec or #create_subprocess_shell to Async",
        ),
        (
            "Async.subprocess()",
            "TypeError: Async.subprocess is not called — read its attributes, as in"
            " Async.subprocess.PIPE",
        ),
    ],
    ids=[
        "no-program",
        "no-cmd",
        "a-bad-word",
        "a-bad-cmd",
        "text",
        "shell",
        "unknown-keyword",
        "a-bad-stream",
        "process",
        "subprocess",
    ],
)
def test_subprocesses_refuse_in_poop_s_words(body: str, refusal: str) -> None:
    assert _refusal(body) == refusal


def test_communicate_refuses_text(capsys: pytest.CaptureFixture[str]) -> None:
    body = (
        "p = Async.create_subprocess_exec('cat', stdin=Async.subprocess.PIPE)"
        ".await_()\n"
        "Try(lambda: p.communicate('text')).except_(TypeError, lambda e: e.print())"
        ".run()\n"
        "p.communicate().await_()"
    )
    assert _printed(body, capsys) == (
        "TypeError: #communicate's input must be a bytes, a bytearray or a "
        "memoryview, got a str\n"
    )
