import contextlib
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.contextlib_ import Contextlib

if TYPE_CHECKING:
    import pathlib

# An async generator turned into a manager, a decorator, async generators'
# closing, and the two abstract bases a Python class inherits.
_LEFT_OUT = {
    "ContextDecorator",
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


_ASYNC_MAIN = """
class Main(object):
    async def bye(self, who):
        ("bye " + who).print()

    async def body(self, stack):
        stack.push_async_callback(self.bye, "ana")
        stack.callback(lambda: "sync".print())
        stack.push_async_exit(lambda kind, error, trace: self.bye("exit"))
        stack.push(lambda kind, error, trace: "pushed".print())
        stack.enter_context(Contextlib.nullcontext(3)).print()
        stack.enter_async_context(self.lock).await_().print()
        self.lock.locked().print()

    async def fail(self, stack):
        stack.push_async_exit(lambda kind, error, trace: self.drop(kind))
        1 / 0

    async def drop(self, kind):
        kind.name().print()
        return True

    async def main(self):
        self.lock = Async.Lock()
{body}


Async.run(Main().main())
"""


def _async(body: str) -> str:
    return _ASYNC_MAIN.format(
        body="\n".join(f"        {line}" for line in body.splitlines())
    )


def test_an_async_exit_stack_unwinds_last_in_first_out(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _async(
        "AsyncWith(lambda: Contextlib.AsyncExitStack()).do(lambda s: self.body(s)).await_()\n"
        "self.lock.locked().print()"
    )
    assert _printed(source, capsys) == (
        "3\nNone\nTrue\npushed\nbye exit\nsync\nbye ana\nFalse\n"
    )


def test_an_async_exit_may_drop_the_failure(capsys: pytest.CaptureFixture[str]) -> None:
    source = _async(
        "AsyncWith(lambda: Contextlib.AsyncExitStack()).do(lambda s: self.fail(s)).await_().print()"
    )
    assert _printed(source, capsys) == "ZeroDivisionError\nNone\n"


def test_an_async_stack_is_closed_and_moved(capsys: pytest.CaptureFixture[str]) -> None:
    source = _async(
        "first = Contextlib.AsyncExitStack()\n"
        'first.push_async_callback(self.bye, "moved")\n'
        "first.push_async_exit(Contextlib.AsyncExitStack())\n"
        "second = first.pop_all()\n"
        "first.aclose().await_().print()\n"
        "second.aclose().await_()\n"
        "second.print()"
    )
    assert _printed(source, capsys) == "None\nbye moved\n<AsyncExitStack>\n"


def test_an_async_stack_takes_a_synchronous_manager_s_exit(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _async(
        "AsyncWith(lambda: Contextlib.AsyncExitStack()).do(lambda s: "
        "[s.push(Contextlib.suppress(ZeroDivisionError)).print(), 1 / 0]"
        ").await_().print()\n"
        "Try(lambda: AsyncWith(lambda: Contextlib.AsyncExitStack()).do(lambda s: "
        "[s.push(Contextlib.suppress(KeyError)), 1 / 0])).except_("
        'ZeroDivisionError, lambda e: "not dropped").await_().print()'
    )
    assert _printed(source, capsys) == "<suppress>\nNone\nnot dropped\n"


@pytest.mark.parametrize(
    ("body", "message"),
    [
        (
            "s = Contextlib.AsyncExitStack()\n"
            "s.push_async_callback(lambda: 5)\n"
            "s.aclose().await_()",
            "#push_async_callback's block answered an int, which cannot be "
            "awaited — hand it an async method",
        ),
        (
            "s = Contextlib.AsyncExitStack()\n"
            "s.push_async_exit(lambda kind, error, trace: True)\n"
            "s.aclose().await_()",
            "#push_async_exit's block answered a bool, which cannot be awaited",
        ),
        (
            "Contextlib.AsyncExitStack().enter_async_context(5)",
            "int does not support the asynchronous context manager protocol",
        ),
        (
            "Contextlib.AsyncExitStack().push_async_exit(5)",
            "#push_async_exit expects an asynchronous manager or a block over a "
            "failure, got an int",
        ),
        (
            "Contextlib.AsyncExitStack().push_async_callback(5)",
            "#push_async_callback expects a block, got an int",
        ),
        (
            "Contextlib.AsyncExitStack().push(5)",
            "#push expects a manager or a block over a failure, got an int",
        ),
        (
            "Contextlib.AsyncExitStack().callback(5)",
            "#callback expects a block, got an int",
        ),
    ],
)
def test_an_async_stack_refuses_in_poop_s_words(body: str, message: str) -> None:
    assert message in _refusal(_async(body))


_TAG = (
    "class Tag(Object):\n"
    "    def __init__(self, name):\n        self.name = name\n"
    "    @Contextlib.contextmanager\n"
    "    def opened(self, extra):\n"
    '        f"<{self.name} {extra}>".print()\n'
    "        yield self.name.upper()\n"
    '        f"</{self.name}>".print()\n'
)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            'With(lambda: Tag("b").opened("x")).do(lambda v: v.print())',
            "<b x>\nB\n</b>",
        ),
        (
            "cm = Contextlib.contextmanager(lambda n: (yield n * 2))\n"
            "With(lambda: cm(21)).do(lambda v: v.print())",
            "42",
        ),
        ('Tag("i").opened("y").class_().name().print()', "GeneratorContextManager"),
        (
            'Try(lambda: With(lambda: Tag("p").opened("z")).do(lambda v: 1 / 0))'
            '.except_(ZeroDivisionError, lambda e: "caught".print()).run()',
            "<p z>\ncaught",
        ),
    ],
    ids=["a-method", "a-block", "the-manager-s-class", "a-failing-body"],
)
def test_contextmanager_makes_a_manager_of_a_generator(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(_TAG + source, capsys) == expected + "\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            "Contextlib.contextmanager(lambda: 5)()",
            "#contextmanager's function must yield, got an int",
        ),
        ("Contextlib.contextmanager(5)", "#contextmanager"),
        ("Contextlib.GeneratorContextManager", "Contextlib does not understand"),
    ],
    ids=["no-yield", "not-a-block", "no-public-class"],
)
def test_contextmanager_refuses_in_poop_words(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


def test_a_generator_context_manager_has_no_constructor() -> None:
    from poop.types.contextlib_ import GeneratorContextManager  # noqa: PLC0415

    with pytest.raises(TypeError, match="has no constructor"):
        GeneratorContextManager()


_CONN = """
class Conn(Object):
    def __init__(self, name):
        self.name = name

    @Contextlib.asynccontextmanager
    async def opened(self):
        f"open {self.name}".print()
        yield self.name.upper()
        f"close {self.name}".print()

class Shut(Object):
    def aclose(self):
        "shut".print()

class Main(Object):
    async def show(self, value):
        value.print()

    async def boom(self, value):
        1 / 0

    async def first(self, stream):
        stream.anext().await_().print()

    async def doubled(self, n):
        yield n * 2

    async def nums(self):
        yield 1
        "after".print()
        yield 2

    async def failing(self):
        AsyncWith(lambda: Conn("p").opened()).do(lambda v: self.boom(v)).await_()

    async def main(self):
{body}

Async.run(Main().main())
"""


def _conn(body: str) -> str:
    # `replace`, not `format`: the program's f-strings hold braces.
    return _CONN.replace(
        "{body}", "\n".join(f"        {line}" for line in body.splitlines())
    )


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        (
            'AsyncWith(lambda: Conn("db").opened()).do(lambda v: self.show(v)).await_()',
            "open db\nDB\nclose db",
        ),
        (
            "cm = Contextlib.asynccontextmanager(self.doubled)\n"
            "AsyncWith(lambda: cm(21)).do(lambda v: self.show(v)).await_()",
            "42",
        ),
        (
            'Conn("x").opened().class_().name().print()',
            "AsyncGeneratorContextManager",
        ),
        ('Conn("x").opened().print()', "<AsyncGeneratorContextManager>"),
        (
            "Try(lambda: self.failing())"
            '.except_(ZeroDivisionError, lambda e: "caught".print()).await_()',
            "open p\ncaught",
        ),
    ],
    ids=["a-method", "a-block", "the-manager-s-class", "its-str", "a-failing-body"],
)
def test_asynccontextmanager_makes_a_manager_of_an_async_generator(
    body: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(_conn(body), capsys) == expected + "\n"


def test_aclosing_closes_an_async_generator(capsys: pytest.CaptureFixture[str]) -> None:
    source = _conn(
        "g = self.nums()\n"
        "AsyncWith(lambda: Contextlib.aclosing(g)).do(lambda s: self.first(s)).await_()\n"
        "g.anext(5).await_().print()\n"
        "Contextlib.aclosing(g).print()"
    )
    assert _printed(source, capsys) == "1\n5\n<aclosing>\n"


@pytest.mark.parametrize(
    ("body", "refusal"),
    [
        (
            "Contextlib.asynccontextmanager(lambda: 5)()",
            "#asynccontextmanager's function must be an async method that yields, "
            "got an int",
        ),
        (
            "Contextlib.asynccontextmanager(self.show)(1)",
            "#asynccontextmanager's function must be an async method that yields, "
            "got a coroutine",
        ),
        ("Contextlib.asynccontextmanager(5)", "#asynccontextmanager"),
        (
            "Contextlib.aclosing(5)",
            "#aclosing expects something that understands #aclose, such as an "
            "async generator, got an int",
        ),
        (
            "AsyncWith(lambda: Contextlib.aclosing(Shut()))"
            ".do(lambda s: self.show(1)).await_()",
            "#aclosing's #aclose answered a NoneType, which cannot be awaited — hand "
            "it an async generator",
        ),
    ],
    ids=["no-yield", "a-coroutine", "not-a-block", "no-aclose", "aclose-not-awaitable"],
)
def test_asynccontextmanager_and_aclosing_refuse_in_poop_words(
    body: str, refusal: str
) -> None:
    assert refusal in _refusal(_conn(body))


def test_an_async_generator_context_manager_has_no_constructor() -> None:
    from poop.types.contextlib_ import AsyncGeneratorContextManager  # noqa: PLC0415

    with pytest.raises(TypeError, match="has no constructor"):
        AsyncGeneratorContextManager()
