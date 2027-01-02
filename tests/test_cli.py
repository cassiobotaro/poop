import io
import json
import re
import subprocess
import sys
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

import pytest
from typer.testing import CliRunner

from poop import cli
from poop.cli import app
from poop.errors import ExitCode
from poop.types._unhandled import handle_unhandled
from tests._support import REPO_ROOT, FeedInput, SourceFile, console

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

runner = CliRunner()

_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _plain(text: str) -> str:
    """`text` without colour codes.

    typer forces a colour terminal under `GITHUB_ACTIONS` and highlights
    `--flags` and quoted words inside its own usage errors, so a sentence
    asserted as one substring was split by escape codes on CI and nowhere
    else. POOP's own diagnostics go through its consoles, which only colour
    a real terminal, and need no stripping.
    """
    return _ANSI.sub("", text)


def _run_main(*args: str, **kwargs: Any) -> subprocess.CompletedProcess[str]:
    """`python -m poop <args>` in a subprocess, the module entry point."""
    return subprocess.run(  # noqa: S603
        [sys.executable, "-m", "poop", *args],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        timeout=30,
        check=False,
        **kwargs,
    )


def test_cli_runs_valid_file(source_file: SourceFile) -> None:
    f = source_file('"hi".print()\n', "ok.py")
    result = runner.invoke(app, [str(f)])
    assert result.exit_code == 0
    assert result.stdout == "hi\n"
    assert result.stderr == ""


def test_cli_runs_a_file_its_editor_gave_a_byte_order_mark(tmp_path: Path) -> None:
    # Editors on Windows write a BOM by default. Read as plain `utf-8` it
    # survives as a literal U+FEFF and the tokenizer answers `invalid
    # non-printable character U+FEFF` — about a character invisible in every
    # editor, from a file `python3` runs. Nothing else in the suite reads
    # bytes that are not plain ASCII.
    f = tmp_path / "bom.py"
    f.write_bytes(b"\xef\xbb\xbf" + b'"hi".print()\n')
    result = runner.invoke(app, [str(f)])
    assert result.exit_code == 0
    assert result.stdout == "hi\n"
    assert result.stderr == ""


@pytest.mark.parametrize(
    ("source", "code"),
    [
        (None, 1),
        ("x = (\n", 2),
        ("print(1)\n", 3),
        ("(1).at(0)\n", 4),
    ],
    ids=["unreadable", "parse", "validation", "execution"],
)
def test_cli_exit_codes_tell_the_failure_kinds_apart(
    source: str | None, code: int, source_file: SourceFile, tmp_path: Path
) -> None:
    # Every failure used to exit 1, so CI could not tell a refused program
    # from one that crashed. `None` is a file that was never written.
    path = tmp_path / "nope.py" if source is None else source_file(source)
    result = runner.invoke(app, [str(path)])
    assert result.exit_code == code
    # A run-time failure is a traceback, ended by its sentence; every other
    # failure is one `poop:` line.
    assert ("Traceback" if code == 4 else "poop:") in result.stderr
    assert result.stdout == ""


def _missing(tmp_path: Path) -> Path:
    return tmp_path / "nope.py"


def _directory(tmp_path: Path) -> Path:
    return tmp_path


def _non_utf8(tmp_path: Path) -> Path:
    # Raises UnicodeDecodeError (a ValueError, not an OSError), which must
    # still yield a clean `poop:` diagnostic rather than leaking a traceback.
    f = tmp_path / "latin1.py"
    f.write_bytes(b'x = "caf\xe9".print()\n')
    return f


@pytest.mark.parametrize(
    ("make_path", "reason"),
    [
        (_missing, "No such file or directory"),
        (_directory, "Is a directory"),
        (_non_utf8, "invalid continuation byte"),
    ],
    ids=["missing-file", "directory", "non-utf8"],
)
def test_cli_an_unreadable_source_shows_a_clean_diagnostic(
    make_path: Callable[[Path], Path], reason: str, tmp_path: Path
) -> None:
    # An unreadable path is a user mistake, not a traceback.
    result = runner.invoke(app, [str(make_path(tmp_path))])
    assert result.exit_code == 1
    assert "poop: cannot read" in result.stderr
    assert reason in result.stderr
    assert "Traceback" not in result.stderr
    assert result.stdout == ""


def test_cli_error_shows_source_line_with_caret(source_file: SourceFile) -> None:
    f = source_file("x = 1\ny = len(x)\n", "bad.py")
    result = runner.invoke(app, [str(f)])
    assert result.exit_code == 3
    assert "  2 | y = len(x)" in result.stderr
    assert "    |     ^" in result.stderr
    assert result.stdout == ""


def test_cli_caret_column_matches_offset(source_file: SourceFile) -> None:
    f = source_file("if x:\n    pass\n", "bad.py")
    result = runner.invoke(app, [str(f)])
    assert result.exit_code == 3
    assert "  1 | if x:" in result.stderr
    assert "    | ^" in result.stderr
    assert result.stdout == ""


def test_cli_runtime_error_is_a_python_traceback(source_file: SourceFile) -> None:
    source = "class A(Object):\n    def go(self):\n        return 1 / 0\n\nA().go()\n"
    f = source_file(source, "prog.py")
    result = runner.invoke(app, [str(f)])
    assert result.exit_code == 4
    assert _plain(result.stderr).splitlines() == [
        "Traceback (most recent call last):",
        f'  File "{f}", line 5, in <module>',
        "    A().go()",
        "    ~~~~~~^^",
        f'  File "{f}", line 3, in go',
        "    return 1 / 0",
        "           ~~^~~",
        "ZeroDivisionError: division by zero",
    ]
    assert result.stdout == ""


def test_cli_a_block_s_frame_is_named_block(source_file: SourceFile) -> None:
    f = source_file("[1].do(lambda x: x / 0)\n", "prog.py")
    result = runner.invoke(app, [str(f)])
    err = _plain(result.stderr)
    assert f'  File "{f}", line 1, in <block>' in err.splitlines()
    assert "<lambda>" not in err


def test_cli_recursion_is_counted_not_printed(source_file: SourceFile) -> None:
    source = (
        "class N(Object):\n"
        "    def go(self, n):\n"
        "        return (n == 0).if_true_if_false(lambda: 0, lambda: self.go(n - 1))\n"
        "N().go(100000)\n"
    )
    result = runner.invoke(app, [str(source_file(source))])
    lines = _plain(result.stderr).splitlines()
    assert result.exit_code == 4
    # One more of either when the limit cuts the last pair in half.
    assert sum(1 for line in lines if line.endswith(", in go")) in {3, 4}
    assert sum(1 for line in lines if line.endswith(", in <block>")) in {3, 4}
    assert any(
        line.startswith("  [Previous 2 frames repeated ")
        and line.endswith(" more times]")
        for line in lines
    )
    assert lines[-1].startswith("RecursionError: this recursion went too deep")


def test_cli_reports_a_failure_before_the_programs_threads_end(
    source_file: SourceFile,
) -> None:
    # As Python does: a thread that never ends would hide why the program failed.
    source = (
        "Threading.Thread(target=lambda: (Time.sleep(0.5), "
        '"late".print(file=Sys.stderr))).start()\n'
        '"a".at(9)\n'
    )
    result = _run_main(str(source_file(source)), stdin=subprocess.DEVNULL)
    assert result.returncode == 4
    lines = result.stderr.splitlines()
    assert lines[0].startswith("Traceback")
    assert lines[-2].startswith("IndexError")
    assert lines[-1] == "late"


def test_cli_a_refused_program_keeps_its_one_line_report(
    source_file: SourceFile,
) -> None:
    result = runner.invoke(app, [str(source_file("print(1)\n"))])
    assert result.stderr.startswith("poop: ")
    assert "Traceback" not in result.stderr


_RAISES_IN_A_HANDLER = (
    "Try(lambda: 1 / 0).except_(ZeroDivisionError, lambda e: {}).run()\n"
)


@pytest.mark.parametrize(
    ("handler", "between"),
    [
        (
            'KeyError.raise_("outer")',
            "During handling of the above exception, another exception occurred:",
        ),
        (
            'KeyError("outer").raise_from(e)',
            "The above exception was the direct cause of the following exception:",
        ),
        ('KeyError("outer").raise_from(None)', None),
    ],
    ids=["context", "cause", "suppressed"],
)
def test_cli_runtime_error_lays_the_chain_out_as_python_does(
    source_file: SourceFile, handler: str, between: str | None
) -> None:
    source = _RAISES_IN_A_HANDLER.format(handler)
    f = source_file(source)
    result = runner.invoke(app, [str(f)])
    assert result.exit_code == 4
    final = [
        "Traceback (most recent call last):",
        f'  File "{f}", line 1, in <module>',
        f"    {source.rstrip()}",
    ]
    lines = _plain(result.stderr).splitlines()
    assert lines[-1] == "KeyError: outer"
    if between is None:
        assert lines.count("Traceback (most recent call last):") == 1
        assert lines[:3] == final
        return
    assert lines.count("Traceback (most recent call last):") == 2
    index = lines.index(between)
    assert lines[index - 2 : index + 2] == [
        "ZeroDivisionError: division by zero",
        "",
        between,
        "",
    ]
    assert lines[index + 2 : index + 5] == final


def test_cli_an_error_poop_composed_shows_no_chain(source_file: SourceFile) -> None:
    # Every POOP sentence is raised `from None` over CPython's own exception;
    # the report must not list that native as a link.
    result = runner.invoke(app, [str(source_file("[1].at(5)\n"))])
    assert result.exit_code == 4
    lines = _plain(result.stderr).splitlines()
    assert lines.count("Traceback (most recent call last):") == 1
    assert lines[-1] == "IndexError: list has no element at 5 — it has 1 element"


def test_cli_validators_only_no_errors(source_file: SourceFile) -> None:
    f = source_file('"hi".print()\n', "ok.py")
    result = runner.invoke(app, [str(f), "--validators-only"])
    assert result.exit_code == 0
    assert result.stdout == "No validation errors.\n"
    assert result.stderr == ""


def test_cli_validators_only_reports_all_errors(source_file: SourceFile) -> None:
    f = source_file("if x:\n    print(x)\n", "bad.py")
    result = runner.invoke(app, [str(f), "--validators-only"])
    assert result.exit_code == 3
    # Both if and print should be reported
    assert "if" in result.stderr
    assert "print" in result.stderr
    assert result.stdout == ""


def test_cli_validators_only_shows_snippet_per_error(source_file: SourceFile) -> None:
    f = source_file("if x:\n    print(x)\n", "bad.py")
    result = runner.invoke(app, [str(f), "--validators-only"])
    assert result.exit_code == 3
    assert "  1 | if x:" in result.stderr
    assert "  2 |     print(x)" in result.stderr
    assert "    |     ^" in result.stderr
    assert result.stdout == ""


def test_cli_validators_only_reports_parse_error(source_file: SourceFile) -> None:
    f = source_file("def (\n", "syntax.py")
    result = runner.invoke(app, [str(f), "--validators-only"])
    assert result.exit_code == 2
    assert "poop:" in result.stderr
    assert result.stdout == ""


def test_cli_validators_only_json_reports_errors_as_data(
    source_file: SourceFile,
) -> None:
    f = source_file("print(1)\nx = len([])\n", "bad.py")
    result = runner.invoke(app, [str(f), "--validators-only", "--format", "json"])
    assert result.exit_code == 3
    assert json.loads(result.stdout) == [
        {
            "line": 1,
            "col": 0,
            "message": "print() is forbidden — use obj.print() instead",
            "validator": "no_print",
        },
        {
            "line": 2,
            "col": 4,
            "message": "len() is forbidden — use obj.len() instead",
            "validator": "no_len",
        },
    ]
    assert result.stderr == ""


def test_cli_validators_only_json_on_a_clean_file_is_an_empty_array(
    source_file: SourceFile,
) -> None:
    f = source_file('"x".print()\n', "ok.py")
    result = runner.invoke(app, [str(f), "--validators-only", "--format", "json"])
    assert result.exit_code == 0
    assert result.stdout == "[]\n"
    assert result.stderr == ""


def test_cli_format_json_needs_validators_only(source_file: SourceFile) -> None:
    f = source_file('"x".print()\n', "ok.py")
    result = runner.invoke(app, [str(f), "--format", "json"])
    assert result.exit_code == 2
    assert "--format json needs --validators-only" in _plain(result.stderr)


def test_cli_transformers_only_dumps_ast(source_file: SourceFile) -> None:
    f = source_file('"hi".print()\n', "ok.py")
    result = runner.invoke(app, [str(f), "--transformers-only"])
    assert result.exit_code == 0
    assert "_poop_str" in result.output


def test_cli_a_pipe_runs_as_a_program() -> None:
    # `python3 < file` runs the file; `poop` used to answer a banner and a
    # prompt on stdout between the program's own lines. A subprocess, so
    # stdin really is a pipe. The source is read once: a second read of a
    # pipe yields nothing, which once ran the program as if blank.
    result = _run_main(input='"hello from pipe".print()\n')
    assert result.returncode == 0
    assert result.stdout == "hello from pipe\n"
    assert result.stderr == ""


def test_cli_a_piped_program_runs_in_process() -> None:
    # `CliRunner` hands the command a pipe, which is the non-tty case itself.
    result = runner.invoke(app, [], input='"x".print()\n')
    assert result.exit_code == 0
    assert result.stdout == "x\n"
    assert result.stderr == ""


def test_cli_a_dash_reads_standard_input_in_process() -> None:
    result = runner.invoke(app, ["-"], input='\ufeff"y".print()\n')
    assert result.exit_code == 0
    assert result.stdout == "y\n"


def test_cli_a_dash_is_standard_input() -> None:
    result = _run_main("-", input='"from dash".print()\n')
    assert result.returncode == 0
    assert result.stdout == "from dash\n"


def test_cli_a_piped_program_spends_its_byte_order_mark() -> None:
    result = _run_main(input='\ufeff"hi".print()\n')
    assert result.returncode == 0
    assert result.stdout == "hi\n"


def test_cli_inline_code_runs_as_a_program() -> None:
    result = runner.invoke(app, ["-c", '"abc".len().print()'])
    assert result.exit_code == 0
    assert result.stdout == "3\n"
    assert result.stderr == ""


def test_cli_inline_code_reports_with_a_gutter() -> None:
    # An error in `-c` code reports the same gutter a file gets.
    result = runner.invoke(app, ["-c", "print(1)"])
    assert result.exit_code == 3
    assert "  1 | print(1)" in result.stderr


def test_cli_version_prints_the_installed_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert re.fullmatch(r"poop \d+\.\d+.*\n", result.stdout)
    assert result.stderr == ""


@pytest.mark.parametrize("flag", ["--validators-only", "--transformers-only"])
def test_a_mode_flag_needs_a_source(
    flag: str, monkeypatch: pytest.MonkeyPatch, feed_input: FeedInput
) -> None:
    # On a terminal with nothing to run, the flag used to start the REPL and
    # say nothing about being ignored.
    monkeypatch.setattr(cli, "_stdin_is_a_terminal", lambda: True)
    feed_input(EOFError())
    result = runner.invoke(app, [flag])
    assert result.exit_code == 2
    assert f"{flag} needs a file or piped input" in _plain(result.stderr)
    assert "POOP" not in result.stdout


def test_main_module_runs_file_via_argv(source_file: SourceFile) -> None:
    # Regression: the root `main.py` once called the command function
    # directly (file=None default), ignoring argv and dropping into the REPL.
    # A subprocess, so `poop/__main__.py`'s wiring is exercised end to end.
    f = source_file('"hi".print()\n', "ok.py")
    result = _run_main(str(f), stdin=subprocess.DEVNULL)
    assert result.returncode == 0
    assert "hi" in result.stdout


def test_main_module_runs_an_example() -> None:
    result = _run_main("examples/basics/hello_world.py", stdin=subprocess.DEVNULL)
    assert result.returncode == 0
    assert result.stdout == "Hello, World!\n"


def test_an_error_is_syntax_highlighted_on_a_terminal(
    monkeypatch: pytest.MonkeyPatch, source_file: SourceFile
) -> None:
    # On a colour stderr, a PoopError is rendered via render_error (coloured,
    # highlighted) rather than the plain format_error string.
    buf = io.StringIO()
    monkeypatch.setattr(cli, "ERR", console(buf))
    f = source_file("if x:\n    pass\n", "bad.py")
    result = runner.invoke(app, [str(f)])
    assert result.exit_code == 3
    out = buf.getvalue()
    assert "\x1b[" in out
    assert "poop: if statements are forbidden" in out


def test_cli_no_file_on_a_terminal_starts_the_repl(
    feed_input: FeedInput, monkeypatch: pytest.MonkeyPatch
) -> None:
    # `poop` with no argument and an interactive stdin drops into the REPL;
    # an immediate EOF exits it 0. `CliRunner` pipes stdin, so the terminal
    # is declared.
    monkeypatch.setattr(cli, "_stdin_is_a_terminal", lambda: True)
    feed_input(EOFError())
    result = runner.invoke(app, [])
    assert result.exit_code == 0
    assert "POOP" in result.stdout


def test_cli_transformers_only_colorizes_on_a_terminal(
    monkeypatch: pytest.MonkeyPatch, source_file: SourceFile
) -> None:
    buf = io.StringIO()
    monkeypatch.setattr(cli, "OUT", console(buf))
    f = source_file('"hi".print()\n', "ok.py")
    result = runner.invoke(app, [str(f), "--transformers-only"])
    assert result.exit_code == 0
    out = buf.getvalue()
    assert "\x1b[" in out  # syntax-highlighted AST dump
    assert "_poop_str" in out


def test_entry_point_invokes_the_typer_app(monkeypatch: pytest.MonkeyPatch) -> None:
    called: list[bool] = []
    monkeypatch.setattr(cli, "app", lambda: called.append(True))
    cli.entry_point()
    assert called == [True]


def test_the_two_only_flags_cannot_be_combined(source_file: SourceFile) -> None:
    # Combined, the first one silently won and the second was dropped.
    f = source_file("x = 1\n")
    result = runner.invoke(app, [str(f), "--validators-only", "--transformers-only"])
    assert result.exit_code == 2
    assert "cannot be combined" in _plain(result.stderr)
    assert result.stdout == ""


# --- the program's own arguments ---

_ECHO_ARGV = "Argparse.ArgumentParser().parse_known_args().at(1).print()"


def test_the_words_after_the_file_are_the_programs(source_file: SourceFile) -> None:
    f = source_file(_ECHO_ARGV + "\n")
    result = runner.invoke(app, [str(f), "ana", "--times", "2"])
    assert result.exit_code == 0
    assert result.stdout == "ana --times 2\n"


def test_after_a_double_dash_poops_own_options_are_the_programs(
    source_file: SourceFile,
) -> None:
    f = source_file(_ECHO_ARGV + "\n")
    result = runner.invoke(app, [str(f), "--", "--version", "-c"])
    assert result.exit_code == 0
    assert result.stdout == "--version -c\n"


def test_with_c_every_word_is_the_programs() -> None:
    # As `python3 -c code a b` hands the program `a b`.
    result = runner.invoke(app, ["-c", _ECHO_ARGV, "a", "b"])
    assert result.exit_code == 0
    assert result.stdout == "a b\n"


def test_the_parser_is_named_after_the_program(source_file: SourceFile) -> None:
    f = source_file("Argparse.ArgumentParser().prog.print()\n")
    result = runner.invoke(app, [str(f)])
    assert result.stdout == f"{f.name}\n"
    inline = runner.invoke(app, ["-c", "Argparse.ArgumentParser().prog.print()"])
    assert inline.stdout == "-c\n"


def test_a_usage_error_ends_the_program_with_status_2(source_file: SourceFile) -> None:
    f = source_file(
        "p = Argparse.ArgumentParser()\n"
        'p.add_argument("name")\n'
        "p.parse_args()\n"
        '"not reached".print()\n'
    )
    result = runner.invoke(app, [str(f)])
    assert result.exit_code == 2
    assert result.stdout == ""
    assert "error: the following arguments are required: name" in result.stderr


def test_help_ends_the_program_with_status_0(source_file: SourceFile) -> None:
    f = source_file(
        'p = Argparse.ArgumentParser(description="Greets.")\n'
        "p.parse_args()\n"
        '"not reached".print()\n'
    )
    result = runner.invoke(app, [str(f), "--", "--help"])
    assert result.exit_code == 0
    assert "Greets." in result.stdout
    assert "not reached" not in result.stdout


def test_the_process_arguments_are_restored(source_file: SourceFile) -> None:
    before = sys.argv[:]
    runner.invoke(app, [str(source_file('"x".print()\n')), "a"])
    assert sys.argv == before


@pytest.mark.parametrize(
    ("program", "code"),
    [
        ("exit()", 0),
        ("exit(3)", 3),
        ("quit(4)", 4),
        ("SystemExit.raise_(5)", 5),
        ("Try(lambda: exit(6)).except_(Exception, lambda e: 0).run()", 6),
    ],
)
def test_a_program_s_exit_is_the_process_s_status(program: str, code: int) -> None:
    result = runner.invoke(app, ["-c", f'{program}\n"not reached".print()'])
    assert result.exit_code == code
    assert "not reached" not in result.stdout


def test_an_exit_with_text_prints_it_and_fails() -> None:
    # Run as a process: Python's own exit writes the text to standard error.
    result = _run_main("-c", 'exit("bye")')
    assert result.returncode == 1
    assert result.stderr == "bye\n"


@pytest.mark.parametrize(
    "program", ["KeyboardInterrupt.raise_()", "Signal.raise_signal(Signal.SIGINT)"]
)
def test_ctrl_c_is_reported_with_its_traceback(program: str) -> None:
    # Python prints the traceback and the bare `KeyboardInterrupt`; the status
    # is the one a shell reads for a program Ctrl-C ended (ADR 236).
    result = _run_main("-c", f'"before".print()\n{program}\n"not reached".print()')
    assert result.returncode == ExitCode.INTERRUPTED == 130
    assert result.stdout == "before\n"
    assert "Traceback (most recent call last)" in result.stderr
    assert result.stderr.rstrip().endswith("KeyboardInterrupt")


@pytest.mark.parametrize(
    ("program", "last"),
    [
        ('class Stop(BaseException):\n    pass\n\nStop("now").raise_()', "Stop: now"),
        ('BaseException("x").raise_()', "BaseException: x"),
        (
            'BaseExceptionGroup("g", [KeyboardInterrupt()]).raise_()',
            "BaseExceptionGroup: g (1 sub-exception)",
        ),
    ],
    ids=["a-program-s-own", "the-root", "a-group"],
)
def test_an_uncaught_exception_outside_exception_is_reported(
    program: str, last: str
) -> None:
    # It went past the reporter, and Python printed the interpreter's own
    # traceback (ADR 298).
    result = _run_main("-c", program)
    assert result.returncode == ExitCode.FAILED
    assert last in result.stderr
    assert "poop/executor.py" not in result.stderr


def test_ctrl_c_runs_a_program_s_cleanup() -> None:
    program = (
        "Try(lambda: Signal.raise_signal(Signal.SIGINT))"
        '.except_(KeyboardInterrupt, lambda e: "tidied".print()).run()\n'
        '"after".print()'
    )
    result = _run_main("-c", program)
    assert (result.returncode, result.stdout, result.stderr) == (
        0,
        "tidied\nafter\n",
        "",
    )


# --- a hinted syntax error, however the program is handed over ---

_HINT = (
    "invalid decimal literal — a number takes a message in parentheses: (1).print(…)"
)


def _assert_hinted(result: Any) -> None:
    assert result.exit_code == 2
    assert f"poop: {_HINT}" in result.stderr
    assert "  1 | 1.print()" in result.stderr
    assert "    |  ^" in result.stderr
    assert result.stdout == ""


def test_a_syntax_hint_from_a_file(source_file: SourceFile) -> None:
    _assert_hinted(runner.invoke(app, [str(source_file("1.print()\n"))]))


def test_a_syntax_hint_from_c() -> None:
    _assert_hinted(runner.invoke(app, ["-c", "1.print()"]))


def test_a_syntax_hint_from_standard_input() -> None:
    _assert_hinted(runner.invoke(app, ["-"], input="1.print()\n"))


def test_a_hint_inside_brackets_keeps_the_caret_under_the_receiver() -> None:
    # CPython starts a missing comma's range at the first of the two
    # expressions, so the caret is under the receiver and not the selector.
    result = runner.invoke(app, ["-c", "f(x print)"])
    assert result.exit_code == 2
    assert (
        "poop: invalid syntax. Perhaps you forgot a comma? — "
        "or, if print is a message, write obj.print()"
    ) in result.stderr
    assert "  1 | f(x print)" in result.stderr
    assert "    |   ^" in result.stderr


@pytest.mark.parametrize(
    ("last", "status"),
    [
        ("", 0),
        ("exit(3)\n", 3),
        ("1 / 0\n", ExitCode.FAILED),
    ],
    ids=["ends", "exits", "fails"],
)
def test_a_file_left_open_is_saved_when_the_program_ends(
    source_file: SourceFile, tmp_path: Path, last: str, status: int
) -> None:
    # The block puts the program's names in a cycle with it.
    out = tmp_path / "out.txt"
    source = (
        "show = lambda: 1\n"
        f'f = Path("{out.as_posix()}").open("w")\n'
        'f.write("kept")\n'
        f"{last}"
    )
    result = _run_main(str(source_file(source)))
    assert result.returncode == status
    assert out.read_text(encoding="utf-8") == "kept"


def test_a_del_at_the_exit_finds_the_program_s_names_after_its_exit_handlers(
    source_file: SourceFile,
) -> None:
    source = (
        "show = lambda *told: told.print()\n"
        "class Told(Object):\n"
        "    def __init__(self, name):\n"
        "        self.name = name\n"
        "    def __del__(self):\n"
        "        show(self.name, later)\n"
        'a = Told("a")\n'
        'b = Told("b")\n'
        "later = 5\n"
        "Atexit.register(lambda: show(a.name, b.name))\n"
    )
    result = _run_main(str(source_file(source)))
    first, *gone = result.stdout.splitlines()
    assert first == "a b"
    # Which goes first is the collector's to say: two builds of Python differ.
    assert sorted(gone) == ["a 5", "b 5"]
    assert not result.stderr


def test_a_daemon_thread_keeps_its_names_while_the_process_ends(
    source_file: SourceFile,
) -> None:
    source = (
        "count = 0\n"
        "class Busy(Object):\n"
        "    def run(self):\n"
        "        (lambda: count == 0).while_true(lambda: Time.sleep(0))\n"
        "Threading.Thread(target=Busy().run, daemon=True).start()\n"
    )
    result = _run_main(str(source_file(source)))
    assert (result.returncode, result.stderr) == (0, "")


def test_a_warning_at_the_exit_names_no_file_of_poop_s(
    source_file: SourceFile,
) -> None:
    # In a cycle, so that a collection finds it and not the end of the names.
    source = (
        "class Page(Object):\n"
        "    async def fetch(self):\n"
        "        return 1\n"
        "held = []\n"
        "held.append(held)\n"
        "held.append(Page().fetch())\n"
        "held = None\n"
    )
    result = _run_main(str(source_file(source)))
    assert "coroutine 'Page.fetch' was never awaited" in result.stderr
    assert "executor.py" not in result.stderr


_MISSING = "IndexError: list has no element at 9 — it has 1 element\n"


@pytest.mark.parametrize(
    ("source", "told"),
    [
        (
            "class A:\n    def __del__(self):\n        [1].at(9)\nA()\n",
            "Exception ignored while calling deallocator",
        ),
        # Collected as the interpreter ends, once it can import nothing.
        (
            "class A:\n    def __del__(self):\n        [1].at(9)\na = A()\n",
            "Exception ignored while calling deallocator",
        ),
        (
            "class A:\n    def go(self):\n"
            "        Weakref.finalize(self, lambda: [1].at(9))\n"
            "a = A()\na.go()\n",
            "Traceback",
        ),
        (
            "class M:\n    async def b(self):\n        [1].at(9)\n"
            "    async def m(self):\n"
            "        Async.create_task(self.b())\n"
            "        Async.sleep(0).await_()\n"
            "Async.run(M().m())\n",
            "Task exception was never retrieved",
        ),
        (
            "class M:\n    async def b(self):\n        1\n"
            "    async def m(self):\n"
            "        t = Async.create_task(self.b())\n"
            "        t.add_done_callback(lambda f: [1].at(9))\n"
            "        t.await_()\n"
            "        Async.sleep(0).await_()\n"
            "Async.run(M().m())\n",
            "Exception in callback <block>()\n",
        ),
        (
            "With(lambda: Concurrent.futures.ThreadPoolExecutor(1)).do(\n"
            "    lambda e: e.submit(lambda: 1).add_done_callback(lambda f: [1].at(9))\n"
            ")\n",
            "exception calling callback for <Future",
        ),
        (
            'c = Sqlite3.connect(":memory:")\n'
            'c.create_function("f", 0, lambda: [1].at(9))\n'
            "Sqlite3.enable_callback_tracebacks(True)\n"
            'Try(lambda: c.execute("select f()")).except_(\n'
            "    Sqlite3.Error, lambda e: None\n).run()\n",
            "Exception ignored on sqlite3 callback:\n",
        ),
        (
            "p = Multiprocessing.Pool(1)\n"
            "p.apply_async(lambda: 1, callback=lambda n: [1].at(9))\n"
            "p.close()\np.join()\nTime.sleep(0.2)\n",
            "Exception in thread ",
        ),
    ],
    ids=[
        "del",
        "del at the exit",
        "finalize at the exit",
        "task",
        "task's callback",
        "future's callback",
        "sqlite",
        "pool's callback",
    ],
)
def test_an_error_python_reports_itself_shows_the_programs_lines_alone(
    source: str, told: str, source_file: Callable[[str], Path]
) -> None:
    path = source_file(source)
    result = _run_main(str(path), stdin=subprocess.DEVNULL)
    assert result.returncode == 0
    assert result.stderr.startswith(told)
    assert result.stderr.endswith(_MISSING)
    lines = result.stderr.splitlines()
    files = [line for line in lines if line.startswith("  File ")]
    assert len(files) == 1
    assert str(path) in files[0]


def test_an_error_of_no_program_is_left_to_the_hook_there_was(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    left: list[object] = []
    monkeypatch.setattr(sys, "unraisablehook", left.append)
    monkeypatch.setattr(sys, "excepthook", lambda *args: left.extend(args))
    handle_unhandled()
    failed = ValueError("a")
    told: Any = SimpleNamespace(exc_value=failed)
    sys.unraisablehook(told)
    sys.excepthook(ValueError, failed, None)
    assert left == [told, ValueError, failed, None]
