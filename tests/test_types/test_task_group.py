"""`Async.TaskGroup` and `Async.to_thread` (ADR 353)."""

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter

_MAIN = """
class Main(Object):
    async def work(self, n):
        Async.sleep(0.001 * n).await_()
        return n * 10

    async def bad(self):
        Async.sleep(0.001).await_()
        1 / 0

    async def body(self, tg):
        self.a = tg.create_task(self.work(2))
        self.b = tg.create_task(self.work(1), name="b")

    async def failing(self, tg):
        self.slow = tg.create_task(self.work(500))
        tg.create_task(self.bad())

    async def grouped(self):
        AsyncWith(lambda: Async.TaskGroup()).do(lambda tg: self.failing(tg)).await_()

    async def body_fails(self, tg):
        tg.create_task(self.work(1))
        int("x")

    async def main(self):
{body}

Async.run(Main().main())
"""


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


def test_a_task_group_waits_for_its_tasks(capsys: pytest.CaptureFixture[str]) -> None:
    body = (
        "AsyncWith(lambda: Async.TaskGroup()).do(lambda tg: self.body(tg)).await_()\n"
        "self.a.result().print()\n"
        "self.b.result().print()\n"
        "self.b.get_name().print()"
    )
    assert _printed(body, capsys) == "20\n10\nb\n"


def test_a_failing_task_cancels_the_rest_and_raises_a_group(
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = (
        "Try(lambda: self.grouped())"
        ".except_star(ZeroDivisionError, lambda g: g.exceptions.print()).await_()\n"
        "self.slow.cancelled().print()"
    )
    assert _printed(body, capsys) == "ZeroDivisionError: division by zero\nTrue\n"


def test_a_group_caught_whole_names_its_members(
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = (
        "Try(lambda: self.grouped())"
        ".except_(ExceptionGroup, lambda g: g.exceptions.len().print()).await_()"
    )
    assert _printed(body, capsys) == "1\n"


def test_the_body_s_own_failure_is_raised_in_the_group(
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = (
        "Try(lambda: self.boxed())"
        ".except_star(ValueError, lambda g: 'body failed'.print()).await_()"
    )
    source = _source(body).replace(
        "    async def main(self):",
        "    async def boxed(self):\n"
        "        AsyncWith(lambda: Async.TaskGroup())"
        ".do(lambda tg: self.body_fails(tg)).await_()\n\n"
        "    async def main(self):",
    )
    Interpreter().run_source(source)
    assert capsys.readouterr().out == "body failed\n"


def test_a_task_group_prints_as_its_class(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Async.TaskGroup().print()", capsys) == "<TaskGroup>\n"


@pytest.mark.parametrize(
    ("body", "refusal"),
    [
        (
            "Async.TaskGroup().create_task(5)",
            "TypeError: #create_task expects a coroutine, got an int",
        ),
        (
            "Async.TaskGroup().create_task(self.work(1), name=5)",
            "TypeError: #create_task's name must be a str or none, got an int",
        ),
    ],
    ids=["not-a-coroutine", "a-bad-name"],
)
def test_create_task_refuses_in_poop_s_words(body: str, refusal: str) -> None:
    assert _refusal(body) == refusal


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("Async.to_thread(lambda x: x + 1, 41).await_().print()", "42"),
        (
            'Async.to_thread(lambda s, sep: sep.join([s, s]), "a", sep="-").await_().print()',
            "a-a",
        ),
        (
            "Try(lambda: Async.to_thread(lambda: 1 / 0))"
            ".except_(ZeroDivisionError, lambda e: 'raised'.print()).await_()",
            "raised",
        ),
    ],
    ids=["an-argument", "a-keyword", "its-error"],
)
def test_to_thread_runs_a_block_on_a_thread(
    body: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(body, capsys) == expected + "\n"


@pytest.mark.parametrize(
    ("body", "refusal"),
    [
        (
            "Async.to_thread()",
            "TypeError: #to_thread takes a block to run on a thread, got nothing — "
            "write .to_thread(lambda: …)",
        ),
        (
            "Async.to_thread(5)",
            "TypeError: #to_thread takes a block to run on a thread, got an int — "
            "write .to_thread(lambda: …)",
        ),
    ],
    ids=["nothing", "not-a-block"],
)
def test_to_thread_refuses_in_poop_s_words(body: str, refusal: str) -> None:
    assert _refusal(body) == refusal
