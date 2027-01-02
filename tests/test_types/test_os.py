# ruff: noqa: PTH109 — `Os.getcwd` is held to `os.getcwd`
import os
import posixpath
import subprocess
import sys
lazy import pathlib

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.block import Block
from poop.types.exceptions import PoopExcMeta
from poop.types.int import Int
from poop.types.os_ import Os, OsPath

# Every name of Python's `os` (ADR 248), and the documented ones its `__all__`
# does not list. `_exit` and `_clearenv` stay out, as every
# `_private` name does.
_OS_NAMES = {name for name in os.__all__ if not name.startswith("_")} | {
    "path",
    "process_cpu_count",
    "supports_dir_fd",
    "supports_effective_ids",
    "supports_fd",
    "supports_follow_symlinks",
}

# The child every test of a process that replaces or ends itself runs in: a
# POOP program of its own, so pytest is never forked, replaced or aborted.
_POOP = [sys.executable, "-m", "poop"]

# `os.path`'s names left out: `commonprefix`, deprecated in 3.15, and
# `realpath`'s third and fourth kinds of strictness.
_PATH_LEFT_OUT = {
    "commonprefix",
    "ALLOW_MISSING",
    "ALL_BUT_LAST",
}


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(send: str, kind: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_os_mirrors_every_name_of_pythons() -> None:
    assert {name for name in vars(Os) if is_message(name)} == _OS_NAMES
    assert set(dir(os)) >= _OS_NAMES
    # Each constant is Python's own value.
    for name in _OS_NAMES:
        value = getattr(Os, name)
        if isinstance(value, Int):
            assert value._value == getattr(os, name)


def test_os_path_mirrors_posixpath_but_what_it_leaves_out() -> None:
    mirrored = {name for name in vars(OsPath) if is_message(name)}
    assert mirrored == set(posixpath.__all__) - _PATH_LEFT_OUT
    assert set(posixpath.__all__) >= _PATH_LEFT_OUT


def test_exit_stays_out_as_a_private_name() -> None:
    # `os._exit` is spelled with a leading underscore, which no program sends.
    assert not hasattr(Os, "_exit")
    with pytest.raises(ValidationError, match="._exit is forbidden"):
        Interpreter().run_source("Os._exit(0)")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Os.name()", "Os"),
        ("Os.path.name()", "Os.path"),
        ("Os.environ.class_().name()", "Os.environ"),
    ],
)
def test_the_classes_are_named(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            "Os()",
            "Os has no instances — send its functions to the class, as in Os.getcwd()",
        ),
        (
            "Os.path()",
            "Os.path has no instances — send its functions to it, "
            'as in Os.path.join("a", "b.txt")',
        ),
        (
            "Os.environ.class_()()",
            "Os.environ has no constructor — it is the one environment, "
            'as in Os.environ.at("HOME")',
        ),
    ],
)
def test_none_of_them_has_instances(source: str, sentence: str) -> None:
    assert _refusal(source) == f"TypeError: {sentence} (line 1)"


def test_getcwd(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Os.getcwd().print()", capsys) == f"{os.getcwd()}\n"


def test_a_directory_is_made_listed_renamed_and_emptied(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
root = {str(tmp_path)!r}
made = Os.path.join(root, "made")
Os.mkdir(made)
Path(made).joinpath("a.txt").write_text("hi")
Os.listdir(made).repr().print()
Os.rename(Os.path.join(made, "a.txt"), Os.path.join(made, "b.txt"))
Os.listdir(Path(made)).repr().print()
Os.remove(Os.path.join(made, "b.txt"))
Os.listdir(made).len().print()
"""
    assert _printed(source, capsys) == "['a.txt']\n['b.txt']\n0\n"


def test_mkdir_takes_a_mode(tmp_path: pathlib.Path) -> None:
    Interpreter().run_source(f"Os.mkdir({str(tmp_path / 'm')!r}, 0o700)")
    assert (tmp_path / "m").stat().st_mode & 0o777 == 0o700 & ~_umask()


def _umask() -> int:
    current = os.umask(0)
    os.umask(current)
    return current


def test_listdir_reads_the_working_directory_by_default(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "x").write_text("")
    assert _printed("Os.listdir().repr().print()", capsys) == "['x']\n"


@pytest.mark.parametrize(
    ("send", "kind", "sentence"),
    [
        ('Os.remove("nope.txt")', "FileNotFoundError", "'nope.txt'"),
        ('Os.listdir("nope")', "FileNotFoundError", "'nope'"),
        ('Os.rename("nope", "other")', "FileNotFoundError", "'nope' -> 'other'"),
        ('Os.path.getsize("nope")', "OSError", "'nope'"),
    ],
)
def test_a_missing_file_is_oserrors_mirror(  # noqa: PLR0913, PLR0917 — the case and three fixtures
    send: str,
    kind: str,
    sentence: str,
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    assert _caught(send, kind, capsys) == f"No such file or directory: {sentence}\n"


def test_a_failed_call_names_the_descriptor_it_was_sent(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _caught("Os.stat(99999)", "OSError", capsys) == "Bad file descriptor: 99999\n"
    )


def test_mkdir_on_an_existing_directory(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        _caught(f"Os.mkdir({str(tmp_path)!r})", "FileExistsError", capsys)
        == f"File exists: {str(tmp_path)!r}\n"
    )


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ('Os.remove("a", dir_fd="b")', "#remove's dir_fd must be an int, got a str"),
        (
            "Os.path.samestat(1, 2)",
            "#samestat expects what Os.stat answers, got an int",
        ),
        ("Os.remove(1)", "#remove expects a str, a bytes or a path, got an int"),
        ('Os.mkdir("d", "rw")', "#mkdir's mode must be an int, got a str"),
        ('Os.path.join("a", 1)', "#join expects a str, a bytes or a path, got an int"),
        (
            'Os.path.realpath("a", strict="yes")',
            "#realpath's strict must be a bool, got a str",
        ),
        ("Os.environ.at(1)", "#at's key must be a str, got an int"),
        ('Os.environ.at_put("POOP_K", 1)', "#at_put's value must be a str, got an int"),
        (
            'Os.environ.setdefault("POOP_K", 1)',
            "#setdefault's default must be a str, got an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poops_words(source: str, sentence: str) -> None:
    assert _refusal(source) == f"TypeError: {sentence} (line 1)"


def test_environ_reads_and_writes_the_processs_environment(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("POOP_A", "1")
    monkeypatch.delenv("POOP_B", raising=False)
    source = """
Os.environ.at("POOP_A").print()
Os.environ.get("POOP_A").print()
Os.environ.includes("POOP_B").print()
Os.environ.get("POOP_B").print()
Os.environ.get("POOP_B", "none set").print()
Os.environ.at_put("POOP_B", "2")
Os.environ.setdefault("POOP_B", "3").print()
Subprocess.check_output(["sh", "-c", "echo $POOP_B"], text=True).strip().print()
Os.environ.pop("POOP_B").print()
Os.environ.pop("POOP_B", "gone").print()
Os.environ.keys().includes("POOP_A").print()
Os.environ.values().includes("1").print()
Os.environ.items().includes(("POOP_A", "1")).print()
(Os.environ.len() == Os.environ.copy().len()).print()
Os.environ.copy().at("POOP_A").print()
"""
    assert _printed(source, capsys) == (
        "1\n1\nFalse\nNone\nnone set\n2\n2\n2\ngone\nTrue\nTrue\nTrue\nTrue\n1\n"
    )
    assert "POOP_B" not in os.environ


@pytest.mark.parametrize("send", ['at("POOP_NONE")', 'pop("POOP_NONE")'])
def test_a_missing_variable_is_a_key_error(
    send: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("POOP_NONE", raising=False)
    assert (
        _caught(f"Os.environ.{send}", "KeyError", capsys)
        == "Os.environ has no key 'POOP_NONE'\n"
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ('at_put("POOP=A", "1")', "ValueError: illegal environment variable name"),
        ('at_put("POOP_A", "1\\x00")', "ValueError: embedded null byte"),
        ('setdefault("POOP=A", "1")', "ValueError: illegal environment variable name"),
        ('at_put("", "1")', "OSError: Invalid argument"),
    ],
)
def test_a_variable_the_system_refuses_is_raised_as_its_mirror(
    send: str, sentence: str
) -> None:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(f"Os.environ.{send}")
    assert str(exc_info.value).startswith(sentence)
    assert isinstance(type(exc_info.value.__cause__), PoopExcMeta)


def test_environ_prints_as_python_does() -> None:
    printed = str(Os.environ)
    assert repr(Os.environ) == printed
    assert printed.startswith("environ({")
    assert printed.endswith("})")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Os.path.join("a", "b", "c.txt")', "a/b/c.txt"),
        ('Os.path.join(Path("a"), "b")', "a/b"),
        ('Os.path.basename("a/b.txt")', "b.txt"),
        ('Os.path.dirname("a/b.txt")', "a"),
        ('Os.path.split("a/b.txt").repr()', "('a', 'b.txt')"),
        ('Os.path.splitext("a/b.tar.gz").repr()', "('a/b.tar', '.gz')"),
        ('Os.path.splitdrive("/a").repr()', "('', '/a')"),
        ('Os.path.splitroot("/a/b").repr()', "('', '/', 'a/b')"),
        ('Os.path.normpath("a//b/../c")', "a/c"),
        ('Os.path.normcase("A/b")', "A/b"),
        ('Os.path.isabs("/a")', "True"),
        ('Os.path.commonpath(["/a/b", "/a/c"])', "/a"),
        ('Os.path.relpath("/a/b/c", "/a")', "b/c"),
        ('Os.path.expanduser("~") == Path.home().as_posix()', "True"),
        ("Os.path.sep", "/"),
        ("Os.path.curdir", "."),
        ("Os.path.pardir", ".."),
        ("Os.path.extsep", "."),
        ("Os.path.pathsep", ":"),
        ("Os.path.devnull", "/dev/null"),
        ("Os.path.altsep", "None"),
        ("Os.path.supports_unicode_filenames", "False"),
    ],
)
def test_os_path_answers_as_python_does(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_os_path_reads_the_disk(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("POOP_DIR", "here")
    (tmp_path / "f.txt").write_text("hello")
    (tmp_path / "link").symlink_to(tmp_path / "f.txt")
    source = """
Os.path.exists("f.txt").print()
Os.path.lexists("link").print()
Os.path.isfile("f.txt").print()
Os.path.isdir(".").print()
Os.path.islink("link").print()
Os.path.ismount("/").print()
Os.path.isjunction("f.txt").print()
Os.path.isdevdrive("f.txt").print()
Os.path.getsize("f.txt").print()
(Os.path.getmtime("f.txt") > 0).print()
(Os.path.getatime("f.txt") > 0).print()
(Os.path.getctime("f.txt") > 0).print()
Os.path.samefile("link", "f.txt").print()
(Os.path.realpath("link") == Os.path.abspath("f.txt")).print()
Os.path.realpath("f.txt", strict=True).endswith("f.txt").print()
Os.path.relpath(Os.path.abspath("f.txt")).print()
Os.path.expandvars("$POOP_DIR/x").print()
"""
    assert _printed(source, capsys) == (
        "True\nTrue\nTrue\nTrue\nTrue\nTrue\nFalse\nFalse\n5\n"
        "True\nTrue\nTrue\nTrue\nTrue\nTrue\nf.txt\nhere/x\n"
    )


def _ran(source: str, tmp_path: pathlib.Path) -> subprocess.CompletedProcess[str]:
    """`source` run as a POOP program of its own, its output captured."""
    program = tmp_path / "child.poop"
    program.write_text(source)
    return subprocess.run(  # noqa: S603 — this interpreter, on a file the test wrote
        [*_POOP, str(program)], capture_output=True, text=True, check=False
    )


def test_getpid_and_getppid(capsys: pytest.CaptureFixture[str]) -> None:
    source = "Os.getpid().print()\nOs.getppid().print()"
    assert _printed(source, capsys) == f"{os.getpid()}\n{os.getppid()}\n"


def test_system_answers_the_wait_status(capfd: pytest.CaptureFixture[str]) -> None:
    source = """
"before".print()
Os.system("echo from the shell").print()
status = Os.system("exit 3")
status.print()
Os.waitstatus_to_exitcode(status).print()
Os.WIFEXITED(status).print()
Os.WEXITSTATUS(status).print()
"""
    Interpreter().run_source(source)
    assert capfd.readouterr().out == "before\nfrom the shell\n0\n768\n3\nTrue\n3\n"


def test_popen_reads_and_writes_a_command_s_pipe(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out.txt"
    source = f"""
f = Os.popen("echo hi; exit 2")
f.class_name().print()
f.read().print()
f.close().print()
Os.popen("true").close().print()
w = Os.popen("cat > {out}", "w")
w.write("written").print()
w.close().print()
Path({str(out)!r}).read_text().print()
With(lambda: Os.popen("printf 'a\\nb\\n'")).do(lambda f: f.readlines().repr().print())
"""
    assert _printed(source, capsys) == (
        "PipeFile\nhi\n\n512\nNone\n7\nNone\nwritten\n['a\\n', 'b\\n']\n"
    )


def test_spawn_runs_a_program_beside_this_one(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Os.spawnv(Os.P_WAIT, "/bin/sh", ["sh", "-c", "exit 4"]).print()
Os.spawnve(Os.P_WAIT, "/bin/sh", ["sh", "-c", "exit $X"], {"X": "5"}).print()
Os.spawnvp(Os.P_WAIT, "sh", ["sh", "-c", "exit 6"]).print()
Os.spawnvpe(Os.P_WAIT, "sh", ("sh", "-c", "exit $X"), {"X": "7", "PATH": "/bin:/usr/bin"}).print()
Os.spawnl(Os.P_WAIT, "/bin/sh", "sh", "-c", "exit 8").print()
Os.spawnle(Os.P_WAIT, Path("/bin/sh"), "sh", "-c", "exit $X", {"X": "9"}).print()
Os.spawnlp(Os.P_WAIT, "sh", "sh", "-c", "exit 10").print()
Os.spawnlpe(Os.P_WAIT, "sh", "sh", "-c", "exit $X", {"X": "11", "PATH": "/bin:/usr/bin"}).print()
pid = Os.spawnvp(Os.P_NOWAIT, "sh", ["sh", "-c", "kill -9 $$"])
found = Os.waitpid(pid, 0)
(found.at(0) == pid).print()
Os.WIFSIGNALED(found.at(1)).print()
Os.WTERMSIG(found.at(1)).print()
Os.WIFEXITED(found.at(1)).print()
Os.WCOREDUMP(found.at(1)).print()
Os.WIFSTOPPED(found.at(1)).print()
Os.WSTOPSIG(found.at(1)).print()
Os.WIFCONTINUED(found.at(1)).print()
Os.waitstatus_to_exitcode(found.at(1)).print()
"""
    assert _printed(source, capsys) == (
        "4\n5\n6\n7\n8\n9\n10\n11\nTrue\nTrue\n9\nFalse\nFalse\nFalse\n0\nFalse\n-9\n"
    )


def test_kill_and_wait(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
pid = Os.spawnvp(Os.P_NOWAIT, "sleep", ["sleep", "10"])
Os.waitpid(pid, Os.WNOHANG).repr().print()
Os.kill(pid, 15).print()
found = Os.wait()
(found.at(0) == pid).print()
Os.WTERMSIG(found.at(1)).print()
Try(lambda: Os.waitpid(-12345, 0)).except_(OSError, lambda e: e.print()).run()
other = Os.spawnvp(Os.P_NOWAIT, "sleep", ["sleep", "10"])
Os.kill(other, 9)
Os.waitpid(other, 0).at(0).class_name().print()
Try(lambda: Os.killpg(999999999, 9)).except_(OSError, lambda e: e.kind().name().print()).run()
"""
    assert _printed(source, capsys) == (
        "(0, 0)\nNone\nTrue\n15\nChildProcessError: No child processes\nint\n"
        "ProcessLookupError\n"
    )


# Another test may have left a thread running, which a fork copies.
@pytest.mark.filterwarnings(
    "ignore:This process .* is multi-threaded:DeprecationWarning"
)
def test_fork_copies_the_process(capsys: pytest.CaptureFixture[str]) -> None:
    parent = os.getpid()
    source = """
pid = Os.fork()
(pid == 0).if_true(lambda: Os.execv("/bin/sh", ["sh", "-c", "exit 9"]))
Os.WEXITSTATUS(Os.waitpid(pid, 0).at(1)).print()
"""
    try:
        printed = _printed(source, capsys)
    finally:
        # The child runs `/bin/sh`; were the exec ever to fail, it must not go
        # on as a second pytest.
        if os.getpid() != parent:
            os._exit(1)
    assert printed == "9\n"


def test_a_forked_child_runs_the_rest_of_the_program(tmp_path: pathlib.Path) -> None:
    source = """
"once".print()
pid = Os.fork()
(pid == 0).if_true_if_false(
    lambda: "child".print(),
    lambda: (Os.waitpid(pid, 0), "parent".print()),
)
"""
    done = _ran(source, tmp_path)
    assert done.returncode == 0
    assert done.stdout == "once\nchild\nparent\n"


@pytest.mark.parametrize(
    ("call", "printed"),
    [
        ('Os.execv("/bin/sh", ["sh", "-c", "echo replaced"])', "replaced\n"),
        ('Os.execve("/bin/sh", ["sh", "-c", "echo $X"], {"X": "env"})', "env\n"),
        ('Os.execvp("echo", ["echo", "found"])', "found\n"),
        (
            'Os.execvpe("sh", ["sh", "-c", "echo $X"], {"X": "pe", "PATH": "/bin:/usr/bin"})',
            "pe\n",
        ),
        ('Os.execl("/bin/echo", "echo", "listed")', "listed\n"),
        ('Os.execle("/bin/sh", "sh", "-c", "echo $X", {"X": "le"})', "le\n"),
        ('Os.execlp("echo", "echo", "lp")', "lp\n"),
        (
            'Os.execlpe("sh", "sh", "-c", "echo $X", {"X": "lpe", "PATH": "/bin:/usr/bin"})',
            "lpe\n",
        ),
    ],
)
def test_exec_replaces_the_process(
    call: str, printed: str, tmp_path: pathlib.Path
) -> None:
    done = _ran(f'"before".print()\n{call}\n"never".print()\n', tmp_path)
    assert done.stdout == f"before\n{printed}"


def test_abort_ends_the_process(tmp_path: pathlib.Path) -> None:
    done = _ran('"before".print()\nOs.abort()\n"never".print()\n', tmp_path)
    assert done.returncode == -6
    assert done.stdout == "before\n"


@pytest.mark.parametrize(
    "call",
    [
        'Os.execvp("/no/such/program", ["x"])',
        'Os.execvpe("/no/such/program", ["x"], {"PATH": "/bin"})',
        'Os.execl("/no/such/program", "x")',
        'Os.execle("/no/such/program", "x", {})',
        'Os.execlp("/no/such/program", "x")',
        'Os.execlpe("/no/such/program", "x", {"PATH": "/bin"})',
    ],
    ids=["execvp", "execvpe", "execl", "execle", "execlp", "execlpe"],
)
def test_an_exec_that_finds_no_program_leaves_the_program_running(
    call: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f"Try(lambda: {call}).except_(FileNotFoundError, "
        "lambda e: e.kind().name().print()).run()\n"
        '"still here".print()\n'
    )
    assert _printed(source, capsys) == "FileNotFoundError\nstill here\n"


def test_killpg_with_signal_0_answers_none_for_this_process_s_group(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Signal 0 delivers nothing: the system only checks the group is there.
    assert _printed("Os.killpg(Os.getpgrp(), 0).print()", capsys) == "None\n"


def test_descriptors_are_opened_read_written_and_closed(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = str(tmp_path / "fd.txt")
    source = f"""
fd = Os.open({target!r}, Os.O_WRONLY | Os.O_CREAT | Os.O_TRUNC, 0o644)
Os.write(fd, b"by fd").print()
Os.close(fd)
fd = Os.open(Path({target!r}), Os.O_RDONLY)
Os.read(fd, 100).print()
Os.close(fd)
ends = Os.pipe()
Os.write(ends.at(1), bytearray(b"piped"))
Os.close(ends.at(1))
Os.read(ends.at(0), 100).print()
Os.close(ends.at(0))
fd = Os.open({target!r}, Os.O_WRONLY | Os.O_APPEND)
With(lambda: Os.fdopen(fd, "a")).do(lambda f: f.write(" and fdopen"))
fd = Os.open({target!r}, Os.O_RDONLY)
With(lambda: Os.fdopen(fd, "rb", -1, None, None, None, True)).do(lambda f: f.read().print())
fd = Os.open({target!r}, Os.O_RDONLY)
f = Os.fdopen(fd, encoding="utf-8", errors="strict", newline="", closefd=False)
f.read().print()
f.close()
Os.close(fd)
Try(lambda: Os.close(fd)).except_(OSError, lambda e: e.print()).run()
"""
    assert _printed(source, capsys) == (
        "5\nb'by fd'\nb'piped'\nb'by fd and fdopen'\nby fd and fdopen\n"
        "OSError: Bad file descriptor\n"
    )


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            "Os.system(1)",
            "TypeError: #system's command must be a str or a path, got an int",
        ),
        ("Os.popen(1)", "TypeError: #popen's cmd must be a str, got an int"),
        ('Os.popen("true", 1)', "TypeError: #popen's mode must be a str, got an int"),
        (
            'Os.popen("true", "r", 0)',
            "ValueError: #popen does not support unbuffered streams",
        ),
        ('Os.popen("true", "x")', "ValueError: invalid mode 'x'"),
        ('Os.kill("1", 9)', "TypeError: #kill's pid must be an int, got a str"),
        ('Os.killpg(1, "9")', "TypeError: #killpg's signal must be an int, got a str"),
        (
            'Os.waitpid(1, "0")',
            "TypeError: #waitpid's options must be an int, got a str",
        ),
        (
            'Os.WIFEXITED("0")',
            "TypeError: #WIFEXITED's status must be an int, got a str",
        ),
        (
            "Os.execv(1, [])",
            "TypeError: #execv's path must be a str or a path, got an int",
        ),
        (
            'Os.execv("/bin/true", "true")',
            "TypeError: #execv's args must be a list of strs, got a str",
        ),
        (
            'Os.execv("/bin/true", ["true", 1])',
            "TypeError: #execv's args must be a list of strs, got an int among them",
        ),
        ('Os.execv("/bin/true", [])', "ValueError: #execv's args must not be empty"),
        (
            'Os.execv("/bin/true", [""])',
            "ValueError: #execv's args' first element cannot be empty",
        ),
        (
            'Os.execve("/bin/true", ["true"], {"A": 1})',
            "TypeError: #execve's env must be a dict of strs to strs, got a dict",
        ),
        (
            'Os.execle("/bin/true")',
            "TypeError: #execle needs an environment as its last argument",
        ),
        (
            'Os.spawnv("0", "/bin/true", ["true"])',
            "TypeError: #spawnv's mode must be an int, got a str",
        ),
        ('Os.open("x", "r")', "TypeError: #open's flags must be an int, got a str"),
        ('Os.read(0, "1")', "TypeError: #read's length must be an int, got a str"),
        ('Os.write(1, "x")', "TypeError: #write expects bytes, got a str"),
        ("Os.fdopen(0, 1)", "TypeError: #fdopen's mode must be a str, got an int"),
        (
            'Os.fdopen(0, "r", -1, 1)',
            "TypeError: #fdopen's encoding must be a str, got an int",
        ),
        (
            "Os.fdopen(0, closefd='yes')",
            "TypeError: #fdopen's closefd must be a bool, got a str",
        ),
    ],
)
def test_the_process_calls_refuse_a_wrong_kind_in_poops_words(
    source: str, sentence: str
) -> None:
    assert _refusal(source) == f"{sentence} (line 1)"


# --- the rest of Python's `os`, through one bridge (ADR 248) ---


def test_getenv_and_makedirs_answer_as_pythons(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    deep = tmp_path / "a" / "b"
    printed = _printed(
        f'Os.putenv("POOP_ADR_331", "x")\n'
        f'Os.getenv("POOP_NO_SUCH_VARIABLE", "fallback").print()\n'
        f'Os.makedirs("{deep}", exist_ok=True)\n'
        f'Os.path.isdir("{deep}").print()\n'
        f'Os.removedirs("{deep}")\n'
        f'Os.path.exists("{tmp_path / "a"}").print()\n',
        capsys,
    )
    assert printed == "fallback\nTrue\nFalse\n"


def test_stat_answers_a_tuple_whose_fields_read_by_name(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "f.txt"
    target.write_text("hello", encoding="utf-8")
    printed = _printed(
        f'st = Os.stat("{target}")\n'
        "st.st_size.print()\n"
        "st.at(6).print()\n"
        "st.class_().name().print()\n"
        "(st.n_sequence_fields == 10).print()\n"
        'st.repr().startswith("os.stat_result(st_mode=").print()\n'
        f'Os.stat(Path("{target}")).st_size.print()\n',
        capsys,
    )
    assert printed == "5\n5\nstat_result\nTrue\nTrue\n5\n"


def test_a_struct_is_built_from_a_sequence_as_pythons(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "Os.sched_param(3).sched_priority.print()\n"
        "Os.terminal_size([80, 24]).columns.print()\n"
        "Os.uname().sysname.print()\n",
        capsys,
    )
    assert printed == f"3\n80\n{os.uname().sysname}\n"


def test_walk_goes_on_into_only_what_the_program_leaves(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for name in ("keep", "skip"):
        (tmp_path / name / "inner").mkdir(parents=True)
    printed = _printed(
        "seen = []\n"
        f'Os.walk("{tmp_path}").do(lambda step: [\n'
        '    step.at(1).includes("skip").if_true(lambda: step.at(1).remove("skip")),\n'
        "    seen.append(Os.path.relpath(step.at(0), "
        f'"{tmp_path}")),\n'
        "])\n"
        "seen.sort()\nseen.print()\n",
        capsys,
    )
    assert printed == ". keep keep/inner\n"


def test_fwalk_answers_a_descriptor_with_each_directory(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    printed = _printed(
        f'Os.fwalk("{tmp_path}").do(lambda step: step.len().print())\n', capsys
    )
    assert printed == "4\n"


def test_walk_hands_an_error_to_the_programs_block(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    printed = _printed(
        f'Os.walk("{tmp_path / "missing"}", onerror=lambda e: '
        "e.class_().name().print()).do(lambda step: step.print())\n",
        capsys,
    )
    assert printed == "FileNotFoundError\n"


def test_scandir_answers_entries_and_closes_with_with(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "f.txt").write_text("hi", encoding="utf-8")
    (tmp_path / "d").mkdir()
    printed = _printed(
        f'entries = With(lambda: Os.scandir("{tmp_path}")).do(lambda it: list(it))\n'
        "entries.sort(key=lambda e: e.name)\n"
        "entries.do(lambda e: [e.name, e.is_dir(), e.is_file(follow_symlinks=False), "
        "e.is_symlink(), e.is_junction(), e.stat().st_size > -1, e.inode() > 0].print())\n"
        "entries.at(0).print()\nentries.repr().print()\n"
        "Os.path.basename(entries.at(1).path).print()\n"
        "Os.fspath(entries.at(1)).endswith('f.txt').print()\n"
        f'it = Os.scandir("{tmp_path}")\nit.close()\n',
        capsys,
    )
    assert printed == (
        "d True False False False True True\n"
        "f.txt False True False False True True\n"
        "<DirEntry 'd'>\n[<DirEntry 'd'>, <DirEntry 'f.txt'>]\nf.txt\nTrue\n"
    )


def test_a_dir_entry_has_no_constructor() -> None:
    assert "DirEntry has no constructor — Os.scandir answers them" in _refusal(
        "Os.DirEntry()"
    )


def test_a_dir_entry_refuses_a_flag_that_is_not_one(tmp_path: pathlib.Path) -> None:
    (tmp_path / "f.txt").write_text("hi", encoding="utf-8")
    assert "#follow_symlinks must be a bool, got a str" in _refusal(
        f'list(Os.scandir("{tmp_path}")).at(0).is_dir(follow_symlinks="yes")'
    )


def test_environb_is_the_environment_in_bytes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        'Os.environb.at_put(b"POOP_ADR_331B", b"v")\n'
        'Os.environb.at(b"POOP_ADR_331B").print()\n'
        'Os.environ.at("POOP_ADR_331B").print()\n'
        'Os.environb.pop(b"POOP_ADR_331B").print()\n',
        capsys,
    )
    assert printed == "b'v'\nv\nb'v'\n"


def test_environb_refuses_a_str_key() -> None:
    assert "#at's key must be a bytes, got a str" in _refusal('Os.environb.at("X")')


def test_the_constants_and_the_error_class_are_pythons(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "Os.sep.print()\nOs.SEEK_END.print()\nOs.altsep.print()\n"
        "Os.error.is_identical(OSError).print()\nOs.supports_bytes_environ.print()\n",
        capsys,
    )
    assert printed == f"/\n{os.SEEK_END}\nNone\nTrue\nTrue\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ('Os.chmod(".", "x")', "#chmod cannot take a str and a str"),
        ('Os.chmod(".", mode="x")', "#chmod cannot take a str and a str as mode"),
        ("Os.urandom([])", "#urandom cannot take a list"),
        ('Os.chmod(".")', "Os.chmod() missing required argument 'mode' (pos 2)"),
        ("Os.sched_param()", "Os.sched_param() missing required argument"),
        ("Os.walk(5).do(lambda s: s)", "#walk cannot take an int"),
    ],
)
def test_a_kind_the_native_refuses_is_refused_in_poops_words(
    send: str, sentence: str
) -> None:
    assert sentence in _refusal(send)


def test_a_native_refusing_no_arguments_is_worded_too() -> None:
    from poop.types._os_bridge import reworded  # noqa: PLC0415 — the one case no `os` function reaches

    assert (
        reworded("f", TypeError("bad"), (), {}) == "#f cannot be sent without arguments"
    )


def test_a_missing_file_is_raised_as_its_mirror(tmp_path: pathlib.Path) -> None:
    missing = tmp_path / "missing"
    assert f"No such file or directory: '{missing}'" in _refusal(
        f'Os.rmdir("{missing}")'
    )


def test_a_tuple_answers_as_a_tuple(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Os.getloadavg().class_().name().print()\n", capsys) == "tuple\n"


def test_a_block_python_calls_is_handed_poop_values() -> None:
    from poop.types._os_bridge import _callback  # noqa: PLC0415 — `os` calls back with errors only

    assert _callback(Block(lambda x: x + Int(1)))(2) == 3


def test_a_programs_own_error_from_a_block_goes_on_as_raised(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    printed = _printed(
        f'Try(lambda: Os.walk("{tmp_path / "missing"}", onerror=lambda e: '
        'TypeError("mine").raise_()).do(lambda s: s))'
        ".except_(TypeError, lambda e: e.message().print()).run()\n",
        capsys,
    )
    assert printed == "mine\n"


def test_a_bytes_path_answers_bytes_as_python_s_os_does(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "a.txt").write_text("hi", encoding="utf-8")
    source = f"""
root = {str(tmp_path).encode()!r}
Os.path.join(root, b"a.txt").print()
Os.path.exists(Os.path.join(root, b"a.txt")).print()
Os.path.splitext(b"a.txt").repr().print()
Os.path.basename(b"/x/y").print()
Os.listdir(root).repr().print()
Os.mkdir(Os.path.join(root, b"made"))
Os.path.isdir(Os.path.join(root, b"made")).print()
"""
    root = str(tmp_path).encode()
    assert _printed(source, capsys) == (
        f"{root + b'/a.txt'}\nTrue\n(b'a', b'.txt')\nb'y'\n[b'a.txt']\nTrue\n"
    )


def test_a_str_and_a_bytes_do_not_mix_as_in_python(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _caught('Os.path.join(b"a", "b")', "TypeError", capsys) == (
        "Can't mix strings and bytes in path components\n"
    )


def test_getenv_answers_the_very_default_it_was_given(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Os.getenv("POOP_NO_SUCH_VARIABLE", Counter("a")).repr().print()\n'
        "kept = [1]\n"
        'Os.getenv("POOP_NO_SUCH_VARIABLE", kept).append(2)\n'
        'Os.getenvb(b"POOP_NO_SUCH_VARIABLE", kept).append(3)\n'
        "kept.repr().print()\n"
        'Os.getenv("POOP_NO_SUCH_VARIABLE").repr().print()'
    )
    Interpreter().run_source(source)
    assert capsys.readouterr().out == "Counter({'a': 1})\n[1, 2, 3]\nNone\n"


def test_environ_gives_up_its_first_entry_and_then_all(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(os, "environ", {"A": "1", "B": "2", "C": "3"})
    source = (
        "Os.environ.popitem().repr().print()\n"
        "Os.environ.clear().print()\n"
        "Os.environ.len().print()\n"
        "Try(lambda: Os.environ.popitem()).except_(KeyError, lambda e: e.print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "('A', '1')\nNone\n0\n"
        "KeyError: Os.environ has no element to remove — it is empty\n"
    )


@pytest.mark.parametrize(
    "name",
    [
        "supports_dir_fd",
        "supports_effective_ids",
        "supports_fd",
        "supports_follow_symlinks",
    ],
)
def test_os_tells_which_functions_take_an_option(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f"Os.{name}.len().print()\n"
        f"Os.{name}.includes(Os.stat).print()\n"
        f"Os.{name}.includes(Os.getcwd).print()\n"
    )
    held = getattr(os, name)
    assert _printed(source, capsys) == f"{len(held)}\n{os.stat in held}\nFalse\n"


def test_process_cpu_count(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Os.process_cpu_count().print()", capsys) == (
        f"{os.process_cpu_count()}\n"
    )
