import io
import sys

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter

_LEFT_OUT = {
    "abi_info",
    "activate_stack_trampoline",
    "addaudithook",
    "audit",
    "breakpointhook",
    "call_tracing",
    "deactivate_stack_trampoline",
    "displayhook",
    "dont_write_bytecode",
    "exc_info",
    "excepthook",
    "get_asyncgen_hooks",
    "get_coroutine_origin_tracking_depth",
    "get_lazy_imports",
    "get_lazy_imports_filter",
    "getallocatedblocks",
    "getdlopenflags",
    "getprofile",
    "getrecursionlimit",
    "getrefcount",
    "getsizeof",
    "getswitchinterval",
    "gettrace",
    "getunicodeinternedsize",
    "implementation",
    "intern",
    "is_remote_debug_enabled",
    "is_stack_trampoline_active",
    "lazy_modules",
    "meta_path",
    "modules",
    "monitoring",
    "path",
    "path_hooks",
    "path_importer_cache",
    "pycache_prefix",
    "remote_exec",
    "set_asyncgen_hooks",
    "set_coroutine_origin_tracking_depth",
    "set_lazy_imports",
    "set_lazy_imports_filter",
    "setdlopenflags",
    "setprofile",
    "setrecursionlimit",
    "setswitchinterval",
    "settrace",
    "unraisablehook",
}


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_sys_mirrors_every_public_name_but_the_interpreter_s_machinery() -> None:
    from poop.types.sys_ import Sys  # noqa: PLC0415 — the class itself, to list it

    public = {n for n in dir(sys) if not n.startswith("_")}
    assert {n for n in public - _LEFT_OUT if not hasattr(Sys, n)} == set()
    assert {n for n in _LEFT_OUT if hasattr(Sys, n)} == set()
    assert public >= _LEFT_OUT


def test_argv_is_read_when_sent(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["tool.py", "a", "b"])
    assert _printed("Sys.argv.repr().print()", capsys) == "['tool.py', 'a', 'b']\n"
    monkeypatch.setattr(sys, "argv", ["other.py"])
    assert _printed("Sys.argv.len().print()", capsys) == "1\n"


def test_stdin_is_read_line_by_line(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("one\ntwo\n"))
    source = 'Sys.stdin.do(lambda line: line.upper().print(end=""))'
    assert _printed(source, capsys) == "ONE\nTWO\n"


def test_print_writes_to_standard_error_or_a_file(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
"oops".print(file=Sys.stderr)
Sys.stdout.write("out\\n")
f = Io.StringIO()
"a".print(file=f)
[1, 2].print(file=f, sep="-")
(1, 2).print(file=f)
int.print(file=f)
f.getvalue().repr().print()
"""
    Interpreter().run_source(source)
    out, err = capsys.readouterr()
    assert out == "out\n'a\\n1-2\\n1 2\\nint\\n'\n"
    assert err == "oops\n"


def test_a_stream_is_one_object_and_can_be_put_in_place(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Sys.stdout.is_identical(Sys.stdout).print()
f = Io.StringIO()
old = Sys.stdout
Sys.stdout = f
"hidden".print()
Sys.stdout.is_identical(f).print()
Sys.stdout = old
f.getvalue().repr().print()
"""
    assert _printed(source, capsys) == "True\n'hidden\\nTrue\\n'\n"


def test_redirect_stdout_is_the_stream_sys_answers(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
g = Io.StringIO()
With(lambda: Contextlib.redirect_stdout(g)).do(lambda _: Sys.stdout.write("via"))
g.getvalue().print()
"""
    assert _printed(source, capsys) == "via\n"


def test_exit_raises_system_exit(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "Try(lambda: Sys.exit(3)).except_(SystemExit, lambda e: e.code.print()).run()"
    )
    assert _printed(source, capsys) == "3\n"


def test_exception_is_the_one_a_handler_holds(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Sys.exception().print()
Try(lambda: 1 // 0).except_(
    ZeroDivisionError, lambda e: Sys.exception().message().print()
).run()
"""
    assert _printed(source, capsys) == "None\ndivision by zero\n"


def test_the_constants_are_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Sys.version_info.major.print()
Sys.platform.print()
Sys.maxsize.print()
Sys.float_info.dig.print()
Sys.getdefaultencoding().print()
(Sys.getfilesystemencoding() == "utf-8").print()
Sys.getfilesystemencodeerrors().print()
Sys.stdlib_module_names.includes("json").print()
Sys.is_finalizing().print()
"""
    assert _printed(source, capsys) == (
        f"{sys.version_info.major}\n{sys.platform}\n{sys.maxsize}\n"
        f"{sys.float_info.dig}\nutf-8\n{sys.getfilesystemencoding() == 'utf-8'}\n"
        f"{sys.getfilesystemencodeerrors()}\nTrue\nFalse\n"
    )


def test_int_max_str_digits_is_read_and_set(
    capsys: pytest.CaptureFixture[str],
) -> None:
    before = sys.get_int_max_str_digits()
    try:
        source = """
Sys.set_int_max_str_digits(5000)
Sys.get_int_max_str_digits().print()
Try(lambda: Sys.set_int_max_str_digits(5)).except_(
    ValueError, lambda e: e.message().print()
).run()
"""
        assert _printed(source, capsys) == (
            "5000\nmaxdigits must be >= 640 or 0 for unlimited\n"
        )
    finally:
        sys.set_int_max_str_digits(before)


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            "Sys()",
            'Sys has no instances — send its functions to the class, as in Sys.stderr.write("oops\\n")',
        ),
        ("Sys.stdout = 3", "Sys.stdout must be a file opened as text, got an int"),
        (
            "Sys.stderr = Io.BytesIO()",
            "Sys.stderr must be a file opened as text, got a BytesIO",
        ),
        (
            '"x".print(file=3)',
            "#print's file must be a file opened as text, got an int",
        ),
        ("Sys.platform = 'x'", "Sys is a POOP builtin"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


def test_a_stream_is_none_when_it_is_closed_or_let_go_of(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "stdin", None)
    monkeypatch.setattr(sys, "stdout", sys.stdout)
    source = """
Sys.stdin.print()
shown = Sys.stdout
Sys.stdout = None
"dropped".print()
gone = Sys.stdout.is_none()
Sys.stdout = shown
gone.print()
"""
    assert _printed(source, capsys) == "None\nTrue\n"
