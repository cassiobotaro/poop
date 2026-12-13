"""`Async`'s tasks and futures handed an awaitable other than a coroutine
(`poop/types/async_future.py`)."""

import pytest

from poop.interpreter import Interpreter
from poop.types.async_future import _Callback

_WORK = """
class W(Object):
    async def work(self, n):
        Async.sleep(n / 100).await_()
        return n

"""


def _out(capsys: pytest.CaptureFixture[str], *lines: str) -> str:
    body = "".join(f"        {line}\n" for line in lines)
    Interpreter().run_source(
        f"{_WORK}class Main(W):\n    async def main(self):\n{body}\n"
        "Async.run(Main().main())\n"
    )
    return capsys.readouterr().out


@pytest.mark.parametrize(
    ("make", "printed"),
    [
        pytest.param(
            "Try(lambda: self.work(1)).except_(ValueError, lambda e: 0)",
            "1\n",
            id="try",
        ),
        pytest.param(
            "Try(lambda: ValueError.raise_()).except_(ValueError, lambda e: 9)",
            "9\n",
            id="try_that_catches",
        ),
        pytest.param("self.future(4)", "4\n", id="future"),
    ],
)
def test_a_task_runs_an_awaitable_that_is_not_a_coroutine(
    capsys: pytest.CaptureFixture[str], make: str, printed: str
) -> None:
    # `asyncio` schedules only a coroutine: a `Try` or a `Future` is awaited
    # by one the task runs.
    source = (
        f"{_WORK}class Main(W):\n"
        "    def future(self, n):\n"
        "        f = Async.Future()\n"
        "        f.set_result(n)\n"
        "        return f\n\n"
        "    async def main(self):\n"
        f"        Async.create_task({make}).await_().print()\n\n"
        "Async.run(Main().main())\n"
    )
    Interpreter().run_source(source)
    assert capsys.readouterr().out == printed


def test_wait_for_awaits_a_future(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "f = Async.Future()",
        "f.set_result(3)",
        "Async.wait_for(f, 1).await_().print()",
        "Async.wait_for(Async.create_task(self.work(2)), 1).await_().print()",
    )
    assert out == "3\n2\n"


def test_wait_for_times_out_on_a_future_never_set(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _out(
        capsys,
        "f = Async.Future()",
        "Try(lambda: Async.wait_for(f, 0.01)).except_("
        'TimeoutError, lambda e: "late").await_().print()',
        "f.cancelled().print()",
    )
    assert out == "late\nTrue\n"


def test_a_done_callback_hashes_as_it_compares() -> None:
    # Two callbacks for one block are equal, which is how
    # `remove_done_callback` finds the one `add_done_callback` left, so they
    # hash alike too.
    def block(_future: object) -> None:
        return None

    def other(_future: object) -> None:
        return None

    assert _Callback(block) == _Callback(block)
    assert hash(_Callback(block)) == hash(_Callback(block))
    assert _Callback(block) != _Callback(other)
    assert {_Callback(block), _Callback(block)} == {_Callback(block)}
