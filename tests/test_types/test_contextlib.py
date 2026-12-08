import contextlib
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.contextlib_ import Contextlib

if TYPE_CHECKING:
    import pathlib

# A generator turned into a manager, a decorator, async generators' closing,
# the async stack, and the two abstract bases a Python class inherits.
_LEFT_OUT = {
    "contextmanager",
    "asynccontextmanager",
    "ContextDecorator",
    "aclosing",
    "AsyncExitStack",
    "AbstractContextManager",
    "AbstractAsyncContextManager",
}


@pytest.fixture(autouse=True)
def _in(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "sub").mkdir()


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_contextlib_mirrors_contextlib_s_all_but_the_names_left_out() -> None:
    mirrored = {name for name in vars(Contextlib) if is_message(name)}
    assert mirrored == set(contextlib.__all__) - _LEFT_OUT


def test_contextlib_is_named_contextlib(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Contextlib.name().print()", capsys) == "Contextlib\n"


def test_contextlib_has_no_instances() -> None:
    assert (
        "TypeError: Contextlib has no instances — send its functions to the "
        "class, as in Contextlib.suppress(KeyError)"
    ) in _refusal("Contextlib()")


def test_contextlib_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Contextlib = 1")


def test_suppress_drops_the_failures_it_names(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
With(lambda: Contextlib.suppress(KeyError, ValueError)).do(lambda _: {}.at("x")).print()
With(lambda: Contextlib.suppress()).do(lambda _: 1).print()
Try(lambda: With(lambda: Contextlib.suppress(KeyError)).do(lambda _: 1 / 0)).except_(
    ZeroDivisionError, lambda e: e.message().print()
).run()
Contextlib.suppress(KeyError).print()
"""
    assert _printed(source, capsys) == "None\n1\ndivision by zero\n<suppress>\n"


def test_nullcontext_and_closing_hand_the_body_their_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
With(lambda: Contextlib.nullcontext(5)).do(lambda n: n.print())
With(lambda: Contextlib.nullcontext()).do(lambda n: n.print())
f = Path("a.txt").open("w")
With(lambda: Contextlib.closing(f)).do(lambda g: g.is_identical(f).print())
f.closed.print()
"""
    assert _printed(source, capsys) == "5\nNone\nTrue\nTrue\n"


def test_chdir_moves_the_working_directory_for_the_body(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
here = Path.cwd()
With(lambda: Contextlib.chdir("sub")).do(lambda _: Path.cwd().name.print())
With(lambda: Contextlib.chdir(Path("sub"))).do(lambda _: Path.cwd().name.print())
Path.cwd().is_identical(here).print()
(Path.cwd() == here).print()
"""
    assert _printed(source, capsys) == "sub\nsub\nFalse\nTrue\n"


def test_a_redirect_writes_to_the_file(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
With(lambda: Path("out.txt").open("w")).do(lambda out: With(lambda: Contextlib.redirect_stdout(out)).do(lambda f: [f.is_identical(out).print(), "captured".print()]))
Path("out.txt").read_text().print()
With(lambda: Path("err.txt").open("w")).do(lambda err: With(lambda: Contextlib.redirect_stderr(err)).do(lambda _: 1))
Path("err.txt").read_text().len().print()
"""
    assert _printed(source, capsys) == "True\ncaptured\n\n0\n"


def test_an_exit_stack_unwinds_last_in_first_out(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
With(lambda: Contextlib.ExitStack()).do(lambda stack: [
    stack.callback(lambda: "first in".print()),
    stack.callback(lambda x, y=0: [x, y].print(), "args", y=1),
    stack.enter_context(Path("b.txt").open("w")).write("hi"),
    stack.enter_context(Contextlib.nullcontext(7)).print(),
    stack.push(lambda kind, error, trace: [kind, error, trace].print()),
    stack.push(Contextlib.suppress(KeyError)).print(),
    "body".print(),
])
Path("b.txt").read_text().print()
Contextlib.ExitStack().print()
"""
    assert _printed(source, capsys) == (
        "7\n<suppress>\nbody\nNone None None\nargs 1\nfirst in\nhi\n<ExitStack>\n"
    )


def test_a_pushed_block_sees_the_failure_and_may_drop_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
stack = Contextlib.ExitStack()
stack.push(lambda kind, error, trace: kind.is_subclass(ZeroDivisionError))
stack.push(lambda kind, error, trace: [kind.name(), error.message()].print())
With(lambda: stack).do(lambda _: 1 / 0).print()
Try(lambda: With(lambda: Contextlib.ExitStack()).do(lambda s: [s.enter_context(Contextlib.suppress(KeyError)), 1 / 0])).except_(
    ZeroDivisionError, lambda e: "not dropped".print()
).run()
With(lambda: Contextlib.ExitStack()).do(lambda s: [s.enter_context(Contextlib.suppress(ZeroDivisionError)), 1 / 0]).print()
"""
    assert _printed(source, capsys) == (
        "ZeroDivisionError division by zero\nNone\nnot dropped\nNone\n"
    )


def test_pop_all_moves_the_callbacks(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
first = Contextlib.ExitStack()
first.callback(lambda: "moved".print())
second = first.pop_all()
first.close().print()
second.close()
"""
    assert _printed(source, capsys) == "None\nmoved\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ("Contextlib.suppress(5)", "#suppress expects exception classes, got an int"),
        ("Contextlib.chdir(5)", "#chdir's path must be a str or a path, got an int"),
        (
            "Contextlib.redirect_stdout(5)",
            "#redirect_stdout's new_target must be a file opened as text, got an int",
        ),
        (
            'Contextlib.redirect_stderr(Path("x").open("wb"))',
            "#redirect_stderr's new_target must be a file opened as text, got a File",
        ),
        (
            "Contextlib.ExitStack().enter_context(5)",
            "int does not support the context manager protocol — it cannot be entered",
        ),
        (
            "Contextlib.ExitStack().push(5)",
            "#push expects a manager or a block over a failure, got an int",
        ),
        ("Contextlib.ExitStack().callback(5)", "#callback expects a block, got an int"),
        (
            'With(lambda: Contextlib.chdir("nope")).do(lambda _: 1)',
            "FileNotFoundError: No such file or directory: 'nope'",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert message in _refusal(send)
