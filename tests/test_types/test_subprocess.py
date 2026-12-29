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

# The names of `subprocess.__all__` that `Subprocess` does not answer: none
# since ADR 222.
_LEFT_OUT: set[str] = set()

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
            "Subprocess.run(1)",
            "#run's args must be a str or a list of strs, got an int",
        ),
        (
            'Subprocess.check_output(["ls", 1])',
            "#check_output's args must be a str or a list of strs, "
            "got an int among them",
        ),
        (
            'Subprocess.run(["ls"], shell="yes")',
            "#run's shell must be a bool, got a str",
        ),
        (
            'Subprocess.run(["cat"], input="x")',
            "#run's input must be a bytes-like object, since text is False, got a str",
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
        (
            'Subprocess.Popen(["true"], stdout="x")',
            "#Popen's stdout must be none, an int or a file, got a str",
        ),
        (
            'Subprocess.call(["true"], preexec_fn=1)',
            "#call's preexec_fn must be a block, got an int",
        ),
        (
            'Subprocess.check_call(["true"], bufsize="1")',
            "#check_call's bufsize must be an int, got a str",
        ),
        (
            'Subprocess.run(["true"], pass_fds=["1"])',
            "#run's pass_fds must be a list of ints, got a list",
        ),
        (
            'Subprocess.run(["true"], user=True)',
            "#run's user must be a str or an int, got a bool",
        ),
        (
            'Subprocess.run(["true"], extra_groups=[1.5])',
            "#run's extra_groups must be a list of strs or ints, got a list",
        ),
        (
            'Subprocess.run(["true"], extra_groups="wheel")',
            "#run's extra_groups must be a list of strs or ints, got a str",
        ),
        (
            'Subprocess.run(["true"], encoding=1)',
            "#run's encoding must be a str, got an int",
        ),
        (
            'Subprocess.run(["true"], process_group="0")',
            "#run's process_group must be an int, got a str",
        ),
        (
            'Subprocess.run(["true"], text="yes")',
            "#run's text must be a bool, got a str",
        ),
        (
            'Subprocess.getoutput("true", errors=1)',
            "#getoutput's errors must be a str, got an int",
        ),
        (
            "Subprocess.Popen()",
            "Subprocess.Popen() missing a required argument: 'args'",
        ),
        (
            'Subprocess.run(["true"], foo=1)',
            "Subprocess.run() got an unexpected keyword argument 'foo'",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)


def test_a_str_is_a_program_s_name_as_in_python(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Subprocess.run("true").returncode.print()
Try(lambda: Subprocess.run("ls -l")).except_(OSError, lambda e: e.print()).run()
"""
    assert _printed(source, capsys) == (
        "0\nFileNotFoundError: No such file or directory: 'ls -l'\n"
    )


def test_shell_reads_a_command_line(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
done = Subprocess.run("echo $((1 + 2)); exit 3", shell=True, capture_output=True)
done.returncode.print()
done.stdout.print()
Subprocess.check_output("echo hi | tr a-z A-Z", shell=True, text=True).print()
Subprocess.run(["echo $0 $1", "zero", "one"], shell=True, capture_output=True, text=True).stdout.print()
"""
    assert _printed(source, capsys) == "3\nb'3\\n'\nHI\n\nzero one\n\n"


def test_no_list_is_an_index_error_as_in_python(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Try(lambda: Subprocess.run([])).except_(IndexError, lambda e: e.print()).run()
"""
    assert _printed(source, capsys) == "IndexError: list index out of range\n"


def test_call_and_check_call(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Subprocess.call(["true"]).print()
Subprocess.call(["sh", "-c", "exit 3"]).print()
Subprocess.call("exit 4", shell=True).print()
Subprocess.check_call(["true"]).print()
Try(lambda: Subprocess.check_call(["sh", "-c", "exit 3"])).except_(
    Subprocess.CalledProcessError, lambda e: (e.returncode.print(), e.cmd.repr().print())
).run()
Try(lambda: Subprocess.call(["sleep", "5"], timeout=0.1)).except_(
    Subprocess.TimeoutExpired, lambda e: e.timeout.print()
).run()
"""
    assert _printed(source, capsys) == "0\n3\n4\n0\n3\n['sh', '-c', 'exit 3']\n0.1\n"


def test_getoutput_and_getstatusoutput(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Subprocess.getoutput("echo a; echo b").repr().print()
Subprocess.getstatusoutput("echo oops; exit 3").repr().print()
Subprocess.getstatusoutput(["echo", "x"]).repr().print()
"""
    assert _printed(source, capsys) == "'a\\nb'\n(3, 'oops')\n(0, '')\n"


def test_the_constants_are_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Subprocess.PIPE.print()
Subprocess.STDOUT.print()
Subprocess.DEVNULL.print()
"""
    assert _printed(source, capsys) == "-1\n-2\n-3\n"


def test_run_takes_popen_s_streams(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out.txt"
    source = f"""
done = Subprocess.run(["sh", "-c", "echo out; echo err >&2"], stdout=Subprocess.PIPE, stderr=Subprocess.STDOUT)
done.stdout.print()
done.stderr.print()
Subprocess.run(["echo", "quiet"], stdout=Subprocess.DEVNULL).stdout.print()
With(lambda: Path({str(out)!r}).open("w")).do(
    lambda f: Subprocess.run(["echo", "to a file"], stdout=f)
)
Path({str(out)!r}).read_text().print()
With(lambda: Path({str(out)!r}).open("rb")).do(
    lambda f: Subprocess.run(["cat"], stdin=f, capture_output=True).stdout.print()
)
"""
    assert _printed(source, capsys) == (
        "b'out\\nerr\\n'\nNone\nNone\nto a file\n\nb'to a file\\n'\n"
    )


def test_popen_communicates(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
p = Subprocess.Popen(["cat"], stdin=Subprocess.PIPE, stdout=Subprocess.PIPE, text=True)
p.returncode.print()
p.args.repr().print()
p.pid.class_name().print()
p.text_mode.print()
p.universal_newlines.print()
p.communicate("hello").repr().print()
p.returncode.print()
p.repr().print()
p.encoding.print()
p.errors.print()
p.class_name().print()
"""
    assert _printed(source, capsys) == (
        "None\n['cat']\nint\nTrue\nTrue\n('hello', None)\n0\n"
        "<Popen: returncode: 0 args: ['cat']>\nutf-8\nNone\nPopen\n"
    )


def test_popen_s_pipes_are_files(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
p = Subprocess.Popen(["cat"], stdin=Subprocess.PIPE, stdout=Subprocess.PIPE)
p.stdin.class_name().print()
p.stderr.print()
p.stdin.write(b"line\\n")
p.stdin.close()
p.stdout.read().print()
p.stdout.close()
p.wait().print()
q = Subprocess.Popen(["printf", "a\\nb\\n"], stdout=Subprocess.PIPE, encoding="utf-8")
q.stdout.readlines().repr().print()
q.stdout.close()
q.wait().print()
"""
    assert _printed(source, capsys) == (
        "File\nNone\nb'line\\n'\n0\n['a\\n', 'b\\n']\n0\n"
    )


def test_popen_polls_signals_and_kills(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
p = Subprocess.Popen(["sleep", "10"])
p.poll().print()
p.kill().print()
p.wait().print()
p.poll().print()
q = Subprocess.Popen(["sleep", "10"])
q.terminate()
q.wait().print()
r = Subprocess.Popen(["sleep", "10"])
r.send_signal(15)
r.wait().print()
Try(lambda: r.send_signal("TERM")).except_(TypeError, lambda e: e.print()).run()
s = Subprocess.Popen(["sleep", "10"])
Try(lambda: s.wait(timeout=0.1)).except_(
    Subprocess.TimeoutExpired, lambda e: e.timeout.print()
).run()
Try(lambda: s.communicate(timeout=0.1)).except_(
    Subprocess.TimeoutExpired, lambda e: e.kind().name().print()
).run()
s.kill()
s.wait().print()
"""
    assert _printed(source, capsys) == (
        "None\nNone\n-9\n-9\n-15\n-15\n"
        "TypeError: #send_signal's sig must be an int, got a str\n"
        "0.1\nTimeoutExpired\n-9\n"
    )


def test_popen_is_a_context_manager(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
p = With(lambda: Subprocess.Popen(["echo", "w"], stdout=Subprocess.PIPE)).do(
    lambda p: p.stdout.read().print()
)
t = Subprocess.Popen(["true"])
t.print()
t.wait()
"""
    printed = _printed(source, capsys)
    assert printed.startswith("b'w\\n'\n<Popen: returncode: None args: ['true']>")


def test_popen_s_failures_are_mirrored(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Try(lambda: Subprocess.Popen(["poop-no-such-program"])).except_(
    OSError, lambda e: e.print()
).run()
Try(lambda: Subprocess.run(["true"], preexec_fn=lambda: 1 / 0)).except_(
    Subprocess.SubprocessError, lambda e: e.print()
).run()
Try(lambda: Subprocess.run(["true"], startupinfo=1)).except_(
    ValueError, lambda e: e.print()
).run()
Subprocess.run(["sh", "-c", "exit 2"], preexec_fn=lambda: None).returncode.print()
"""
    assert _printed(source, capsys) == (
        "FileNotFoundError: No such file or directory: 'poop-no-such-program'\n"
        "SubprocessError: Exception occurred in preexec_fn.\n"
        "ValueError: startupinfo is only supported on Windows platforms\n"
        "2\n"
    )


def test_popen_s_other_parameters_reach_python(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
Subprocess.check_output(["pwd"], {str(tmp_path)!r}.len() * 0 - 1, cwd={str(tmp_path)!r}, text=True).print()
Subprocess.run(["true"], executable="true", close_fds=False, restore_signals=False, start_new_session=True, pass_fds=[], umask=18, pipesize=-1, creationflags=0).returncode.print()
Subprocess.run(["sh", "-c", "exit 0"], user=None, group=None, extra_groups=None, process_group=None, errors="strict", universal_newlines=False).returncode.print()
"""
    assert _printed(source, capsys) == f"{tmp_path}\n\n0\n0\n"


def test_an_unknown_user_or_group_is_a_key_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # `pwd` and `grp` name the C call, which POOP's sentence leaves out.
    source = """
Try(lambda: Subprocess.run(["true"], extra_groups=["poop-no-such-group"])).except_(
    KeyError, lambda e: e.print()
).run()
Try(lambda: Subprocess.run(["true"], user="poop-no-such-user")).except_(
    KeyError, lambda e: e.print()
).run()
Subprocess.run(
    ["true"], cwd=None, executable=None, stdin=None, preexec_fn=None, env=None,
    user=None, extra_groups=None
).returncode.print()
"""
    assert _printed(source, capsys) == (
        "KeyError: name not found: 'poop-no-such-group'\n"
        "KeyError: name not found: 'poop-no-such-user'\n"
        "0\n"
    )


def test_an_error_s_field_may_be_assigned(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source(
        "class Failed(Subprocess.CalledProcessError):\n"
        "    def __init__(self, code):\n"
        '        super().__init__(code, "make")\n'
        "        self.returncode = code + 1\n"
        "e = Failed(2)\n"
        "(e.returncode, str(e)).print()\n"
    )
    assert capsys.readouterr().out == (
        "3 Command 'make' returned non-zero exit status 3.\n"
    )
