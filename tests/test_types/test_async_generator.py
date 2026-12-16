"""`AsyncGenerator`, `Async.for_each` and `StopAsyncIteration` (ADR 267)."""

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types.async_generator import AsyncGenerator
from poop.types.exceptions import MIRRORS

_TICKER = """
class Ticker(Object):
    async def ticks(self, n):
        yield 1
        got = yield 2
        yield got
        yield n

    @staticmethod
    async def pair():
        yield "a"
        yield "b"

    async def guarded(self):
        Try(lambda: "cleanup".print()).run()
        yield 1
        "after".print()
        yield 2

"""


def _out(main: str, capsys: pytest.CaptureFixture[str]) -> str:
    body = "".join(f"        {line}\n" for line in main.splitlines())
    source = _TICKER + "class Main(Object):\n    async def main(self):\n" + body
    Interpreter().run_source(source + "Async.run(Main().main())\n")
    return capsys.readouterr().out


def _failure(main: str) -> ExecutionError:
    body = "".join(f"        {line}\n" for line in main.splitlines())
    source = _TICKER + "class Main(Object):\n    async def main(self):\n" + body
    with pytest.raises(ExecutionError) as info:
        Interpreter().run_source(source + "Async.run(Main().main())\n")
    return info.value


def test_an_async_method_that_yields_answers_an_async_generator(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _out("g = Ticker().ticks(9)\ng.print()\ng.class_name().print()", capsys)
    assert out == "<async_generator>\nasync_generator\n"


def test_anext_and_asend_walk_it(capsys: pytest.CaptureFixture[str]) -> None:
    main = (
        "g = Ticker().ticks(9)\n"
        "g.anext().await_().print()\n"
        "g.anext().await_().print()\n"
        'g.asend("sent").await_().print()\n'
        "g.anext().await_().print()\n"
        'g.anext("done").await_().print()'
    )
    assert _out(main, capsys) == "1\n2\nsent\n9\ndone\n"


def test_a_yield_anext_resumed_answers_none(capsys: pytest.CaptureFixture[str]) -> None:
    main = "g = Ticker().ticks(9)\ng.anext().await_()\ng.anext().await_()\ng.anext().await_().print()"
    assert _out(main, capsys) == "None\n"


def test_anext_past_the_end_raises_stop_async_iteration() -> None:
    failure = _failure(
        "g = Ticker.pair()\ng.anext().await_()\ng.anext().await_()\ng.anext().await_()"
    )
    assert failure.message == (
        "StopAsyncIteration: async_generator is exhausted — send #anext with a default"
    )


def test_asend_past_the_end_raises_stop_async_iteration() -> None:
    failure = _failure(
        "g = Ticker.pair()\ng.anext().await_()\ng.anext().await_()\ng.asend(1).await_()"
    )
    assert failure.message.startswith("StopAsyncIteration")


def test_athrow_raises_at_the_yield() -> None:
    failure = _failure(
        'g = Ticker.pair()\ng.anext().await_()\ng.athrow(ValueError("in")).await_()'
    )
    assert failure.message == "ValueError: in"


def test_aclose_finishes_it(capsys: pytest.CaptureFixture[str]) -> None:
    main = "g = Ticker().guarded()\ng.anext().await_()\ng.aclose().await_().print()\ng.anext(0).await_().print()"
    assert _out(main, capsys) == "cleanup\nNone\n0\n"


def test_do_is_async_for(capsys: pytest.CaptureFixture[str]) -> None:
    main = (
        "Ticker.pair().do(lambda x: x.print()).await_().print()\n"
        "Ticker().guarded().do(lambda x: Async.sleep(0, x)).await_()"
    )
    assert _out(main, capsys) == "a\nb\nNone\ncleanup\nafter\n"


def test_do_refuses_a_missing_or_wrong_block() -> None:
    assert _failure("Ticker.pair().do()").message == (
        "TypeError: #do takes a block, got nothing — write .do(lambda value: …)"
    )
    assert "#do's argument must be a block" in _failure("Ticker.pair().do(5)").message


def test_for_each_walks_a_program_s_async_iterable(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Countdown(Object):
    def __init__(self, n):
        self.n = n

    def __aiter__(self):
        return self

    async def __anext__(self):
        (self.n == 0).if_true(lambda: StopAsyncIteration.raise_())
        self.n = self.n - 1
        return self.n + 1

class Squares(Object):
    async def __aiter__(self):
        yield 1
        yield 4

class Main(Object):
    async def main(self):
        Async.for_each(Countdown(3), lambda n: n.print()).await_()
        Async.for_each(Squares(), lambda n: n.print()).await_()

Async.run(Main().main())
"""
    Interpreter().run_source(source)
    assert capsys.readouterr().out == "3\n2\n1\n1\n4\n"


@pytest.mark.parametrize(
    ("call", "sentence"),
    [
        (
            "Async.for_each()",
            "TypeError: #for_each takes an async stream and a block — "
            "write .for_each(stream, lambda value: …)",
        ),
        (
            "Async.for_each([1], lambda x: x)",
            "TypeError: #for_each walks an async stream, got a list — send #do to a collection",
        ),
    ],
)
def test_for_each_refuses_wrong_arguments(call: str, sentence: str) -> None:
    with pytest.raises(ExecutionError) as info:
        Interpreter().run_source(call + "\n")
    assert info.value.message == sentence


def test_an_async_generator_has_no_constructor() -> None:
    with pytest.raises(
        MIRRORS["TypeError"], match="cannot create 'async_generator' instances"
    ):
        AsyncGenerator()


def test_stop_async_iteration_is_mirrored_under_exception(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source("StopAsyncIteration.superclass().print()\n")
    assert capsys.readouterr().out == "Exception\n"
