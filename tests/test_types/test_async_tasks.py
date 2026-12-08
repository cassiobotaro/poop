"""`Async`'s tasks, futures, primitives and queues
(`doc/adr/0140-async-exposes-tasks-primitives-and-queues.md`)."""

import asyncio
import contextlib
import gc
import time
import warnings
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter

if TYPE_CHECKING:
    from collections.abc import Generator

_WORK = """
class W(Object):
    async def work(self, n):
        Async.sleep(n / 100).await_()
        return n

    async def fails(self):
        ValueError.raise_("boom")

    async def guarded(self, cm, n):
        return AsyncWith(lambda: cm).do(lambda _: self.work(n)).await_()

    async def drain(self, q, acc):
        item = q.get().await_()
        q.task_done()
        return (item == None).if_true_if_false(
            lambda: Async.sleep(0, acc), lambda: self.drain(q, acc + [item])
        ).await_()

"""


def _main(*lines: str) -> str:
    body = "".join(f"        {line}\n" for line in lines)
    return (
        f"class Main(W):\n    async def main(self):\n{body}\nAsync.run(Main().main())\n"
    )


def _out(capsys: pytest.CaptureFixture[str], *lines: str) -> str:
    Interpreter().run_source(_WORK + _main(*lines))
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(_WORK + source)
    return str(exc_info.value)


@contextlib.contextmanager
def _no_unawaited_warning() -> Generator[None]:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        yield
        gc.collect()
    assert [str(w.message) for w in caught if w.category is RuntimeWarning] == []


# --- Tasks ---


def test_create_task_runs_the_coroutine(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        't = Async.create_task(self.work(1), name="w")',
        "t.print()",
        "t.get_name().print()",
        "t.done().print()",
        "t.await_().print()",
        "t.done().print()",
        "t.result().print()",
        "t.exception().is_none().print()",
    )
    assert out == "<Task>\nw\nFalse\n1\nTrue\n1\nTrue\n"


def test_tasks_run_concurrently(capsys: pytest.CaptureFixture[str]) -> None:
    start = time.perf_counter()
    out = _out(
        capsys,
        "a = Async.create_task(self.work(10))",
        "b = Async.create_task(self.work(10))",
        "(a.await_() + b.await_()).print()",
    )
    assert out == "20\n"
    assert time.perf_counter() - start < 0.18


def test_a_task_built_by_its_class(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(capsys, "Async.Task(self.work(0)).await_().print()")
    assert out == "0\n"


def test_set_name(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "t = Async.create_task(self.work(0))",
        't.set_name("renamed")',
        "t.get_name().print()",
        "t.await_()",
    )
    assert out == "renamed\n"


def test_cancel(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "t = Async.create_task(self.work(50))",
        "Async.sleep(0).await_()",
        't.cancel("stop").print()',
        "t.cancelling().print()",
        "Try(lambda: t).except_(CancelledError, lambda e: e.kind().name()).await_().print()",
        "t.cancelled().print()",
        "t.uncancel().print()",
    )
    assert out == "True\n1\nCancelledError\nTrue\n0\n"


def test_cancel_msg_must_be_text() -> None:
    assert "#cancel's msg must be a str or None, got an int" in _refusal(
        _main("t = Async.create_task(self.work(0))", "t.cancel(5)")
    )


def test_a_failed_task_answers_its_error(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "t = Async.create_task(self.fails())",
        "Async.sleep(0).await_()",
        "t.exception().message().print()",
        "t.exception().kind().name().print()",
    )
    assert out == "boom\nValueError\n"


def test_current_task_is_one_task(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "(Async.current_task() == Async.current_task()).print()",
        "Async.all_tasks().len().print()",
        "Async.all_tasks().includes(Async.current_task()).print()",
    )
    assert out == "True\n1\nTrue\n"


def test_create_task_outside_a_loop() -> None:
    with _no_unawaited_warning():
        refusal = _refusal("Async.create_task(W().work(0))")
    assert (
        "RuntimeError: no running event loop — send #create_task inside an async method"
        in refusal
    )


def test_future_outside_a_loop() -> None:
    assert "no running event loop — send #Future inside an async method" in (
        _refusal("Async.Future()")
    )


def test_current_task_outside_a_loop() -> None:
    assert "no running event loop — send #current_task" in _refusal(
        "Async.current_task()"
    )


@pytest.mark.parametrize(
    ("call", "sentence"),
    [
        ("Async.create_task(5)", "#create_task expects a coroutine, got an int"),
        ("Async.create_task()", "#create_task expects a coroutine, got nothing"),
        (
            "Async.create_task(self.work(0), name=5)",
            "#create_task's name must be a str or None, got an int",
        ),
    ],
)
def test_create_task_refusals(call: str, sentence: str) -> None:
    with _no_unawaited_warning():
        assert sentence in _refusal(_main(call))


def test_eager_start(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "t = Async.create_task(self.work(0), eager_start=True)",
        "t.await_().print()",
    )
    assert out == "0\n"


# --- Futures ---


def test_future_set_and_awaited(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "f = Async.Future()",
        "f.done().print()",
        "f.add_done_callback(lambda fut: fut.result().print())",
        "f.set_result(7)",
        "f.await_().print()",
        "Async.sleep(0).await_()",
    )
    assert out == "False\n7\n7\n"


def test_remove_done_callback(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "f = Async.Future()",
        "block = lambda fut: fut.result().print()",
        "f.add_done_callback(block)",
        "f.remove_done_callback(block).print()",
        "f.set_result(1)",
        "Async.sleep(0).await_()",
    )
    assert out == "1\n"


def test_future_set_exception(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "f = Async.Future()",
        'f.set_exception(KeyError("k"))',
        "Try(lambda: f).except_(KeyError, lambda e: e.kind().name()).await_().print()",
        "g = Async.Future()",
        "g.set_exception(ValueError)",
        "g.exception().kind().name().print()",
    )
    assert out == "KeyError\nValueError\n"


def test_future_set_a_caught_exception(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "f = Async.Future()",
        'Try(lambda: ValueError.raise_("x")).except_(ValueError, lambda e: f.set_exception(e)).run()',
        "f.exception().message().print()",
    )
    assert out == "x\n"


def test_set_exception_refuses_a_value() -> None:
    assert "#set_exception expects an exception, got an int" in _refusal(
        _main("Async.Future().set_exception(5)")
    )


def test_result_twice_is_invalid_state(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "f = Async.Future()",
        "f.set_result(1)",
        "Try(lambda: f.set_result(2)).except_(Async.InvalidStateError, lambda e: e.kind().name()).run().print()",
    )
    assert out == "InvalidStateError\n"


def test_add_done_callback_refuses_a_value() -> None:
    assert "#add_done_callback expects a block, got an int" in _refusal(
        _main("Async.Future().add_done_callback(1)")
    )


# --- wait_for, wait, shield, as_completed ---


def test_wait_for_answers_in_time(capsys: pytest.CaptureFixture[str]) -> None:
    assert _out(capsys, "Async.wait_for(self.work(1), 1).await_().print()") == "1\n"


def test_wait_for_times_out(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        'Try(lambda: Async.wait_for(self.work(50), 0.01)).except_(TimeoutError, lambda e: "late").await_().print()',
    )
    assert out == "late\n"


def test_wait_for_refusals() -> None:
    with _no_unawaited_warning():
        refusal = _refusal(_main('Async.wait_for(self.work(0), "1")'))
    assert "#wait_for's timeout must be a number or None, got a str" in refusal
    assert "#wait_for expects a coroutine, got an int" in _refusal(
        _main("Async.wait_for(5, 1)")
    )


def test_wait_first_completed(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "slow = Async.create_task(self.work(20))",
        "fast = Async.create_task(self.work(1))",
        "pair = Async.wait([slow, fast], return_when=Async.FIRST_COMPLETED).await_()",
        "pair.at(0).includes(fast).print()",
        "pair.at(1).includes(slow).print()",
        "slow.cancel()",
    )
    assert out == "True\nTrue\n"


def test_wait_all_with_timeout(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "t = Async.create_task(self.work(1))",
        "Async.wait([t], timeout=1).await_().at(0).len().print()",
    )
    assert out == "1\n"


@pytest.mark.parametrize(
    ("call", "sentence"),
    [
        (
            "Async.wait([self.work(0)])",
            "#wait expects tasks or futures, got a coroutine — wrap it with "
            "Async.create_task",
        ),
        ("Async.wait([])", "#wait expects at least one task or future"),
        (
            'Async.wait([Async.Future()], return_when="ANY")',
            "#wait's return_when must be Async.FIRST_COMPLETED, "
            "Async.FIRST_EXCEPTION or Async.ALL_COMPLETED, got a str",
        ),
        ("Async.wait(5)", "#wait expects a collection, got an int"),
    ],
)
def test_wait_refusals(call: str, sentence: str) -> None:
    with _no_unawaited_warning():
        assert sentence in _refusal(_main(call))


def test_constants_are_attributes(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source(
        "Async.FIRST_COMPLETED.print()\n"
        "Async.FIRST_EXCEPTION.print()\n"
        "Async.ALL_COMPLETED.print()\n"
    )
    assert capsys.readouterr().out == (
        "FIRST_COMPLETED\nFIRST_EXCEPTION\nALL_COMPLETED\n"
    )


def test_shield(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "s = Async.shield(self.work(1))",
        "s.print()",
        "s.await_().print()",
        "Async.shield(Async.create_task(self.work(0))).await_().print()",
    )
    assert out == "<Future>\n1\n0\n"


def test_shield_outside_a_loop() -> None:
    with _no_unawaited_warning():
        assert "no running event loop — send #shield" in _refusal(
            "Async.shield(W().work(0))"
        )


def test_as_completed_in_finishing_order(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "it = Async.as_completed([self.work(3), self.work(1)])",
        "it.print()",
        "it.next().await_().print()",
        "it.next().await_().print()",
        "it.has_next().print()",
    )
    assert out == "<as_completed>\n1\n3\nFalse\n"


def test_as_completed_takes_tasks(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "t = Async.create_task(self.work(0))",
        "Async.as_completed([t], timeout=1).next().await_().print()",
    )
    assert out == "0\n"


def test_as_completed_refusals() -> None:
    with _no_unawaited_warning():
        refusal = _refusal(_main("Async.as_completed([self.work(0), 5])"))
    assert "#as_completed expects coroutines, got an int" in refusal
    assert "no running event loop — send #as_completed" in _refusal(
        "Async.as_completed([])"
    )


def test_as_completed_has_no_constructor() -> None:
    assert "as_completed has no constructor" in _refusal(
        _main("Async.as_completed([]).class_()()")
    )


# --- Synchronization primitives ---


def test_lock_guards_with_async_with(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "lock = Async.Lock()",
        "Async.gather(self.guarded(lock, 1), self.guarded(lock, 2)).await_().print()",
        "lock.locked().print()",
        "lock.acquire().await_().print()",
        "lock.locked().print()",
        "lock.release()",
        "lock.locked().print()",
    )
    assert out == "1 2\nFalse\nTrue\nTrue\nFalse\n"


def test_releasing_an_unlocked_lock(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "Try(lambda: Async.Lock().release()).except_(RuntimeError, lambda e: e.message()).run().print()",
    )
    assert out == "Lock is not acquired.\n"


def test_event(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "e = Async.Event()",
        "e.is_set().print()",
        "e.set()",
        "e.wait().await_().print()",
        "e.clear()",
        "e.is_set().print()",
    )
    assert out == "False\nTrue\nFalse\n"


def test_condition(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "c = Async.Condition(Async.Lock())",
        "AsyncWith(lambda: c).do(lambda _: c.wait_for(lambda: True)).await_().print()",
        "c.acquire().await_()",
        "c.notify()",
        "c.notify(2)",
        "c.notify_all()",
        "c.locked().print()",
        "c.release()",
        "Async.Condition().locked().print()",
    )
    assert out == "True\nTrue\nFalse\n"


def test_condition_wait_is_notified(capsys: pytest.CaptureFixture[str]) -> None:
    source = _WORK + (
        "class C(W):\n"
        "    async def waiter(self, c):\n"
        "        return AsyncWith(lambda: c).do(lambda _: c.wait()).await_()\n"
        "    async def notifier(self, c):\n"
        "        Async.sleep(0.01).await_()\n"
        "        return AsyncWith(lambda: c).do(lambda _: Async.sleep(0, c.notify_all())).await_()\n"
        "    async def main(self):\n"
        "        c = Async.Condition()\n"
        "        return Async.gather(self.waiter(c), self.notifier(c)).await_()\n"
        "Async.run(C().main()).repr().print()\n"
    )
    Interpreter().run_source(source)
    assert capsys.readouterr().out == "[True, None]\n"


def test_condition_refuses_a_value() -> None:
    assert "#Condition's lock must be a Lock or None, got an int" in _refusal(
        "Async.Condition(5)"
    )


def test_semaphore_limits_holders(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "s = Async.Semaphore(2)",
        "Async.gather(self.guarded(s, 1), self.guarded(s, 1), self.guarded(s, 1)).await_().print()",
        "s.acquire().await_()",
        "s.acquire().await_()",
        "s.locked().print()",
        "Async.Semaphore().locked().print()",
    )
    assert out == "1 1 1\nTrue\nFalse\n"


def test_semaphore_refuses_a_negative_value() -> None:
    assert "ValueError: Semaphore initial value must be >= 0" in _refusal(
        "Async.Semaphore(-1)"
    )


def test_bounded_semaphore_refuses_an_extra_release(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _out(
        capsys,
        "s = Async.BoundedSemaphore()",
        "Try(lambda: s.release()).except_(ValueError, lambda e: e.message()).run().print()",
    )
    assert out == "BoundedSemaphore released too many times\n"


def test_barrier(capsys: pytest.CaptureFixture[str]) -> None:
    source = _WORK + (
        "class B(W):\n"
        "    async def arrive(self, b):\n"
        "        return b.wait().await_()\n"
        "    async def main(self):\n"
        "        b = Async.Barrier(2)\n"
        "        b.parties.print()\n"
        "        b.n_waiting.print()\n"
        "        b.broken.print()\n"
        "        Async.gather(self.arrive(b), self.arrive(b)).await_().sorted().print()\n"
        "        AsyncWith(lambda: Async.Barrier(1)).do(lambda n: Async.sleep(0, n)).await_().print()\n"
        "        b.abort().await_()\n"
        "        b.broken.print()\n"
        "        Try(lambda: b.wait()).except_(Async.BrokenBarrierError, lambda e: e.kind().name()).await_().print()\n"
        "        b.reset().await_()\n"
        "        b.broken.print()\n"
        "Async.run(B().main())\n"
    )
    Interpreter().run_source(source)
    assert capsys.readouterr().out == (
        "2\n0\nFalse\n0 1\n0\nTrue\nBrokenBarrierError\nFalse\n"
    )


@pytest.mark.parametrize(
    ("call", "sentence"),
    [
        ("Async.Barrier()", "#Barrier expects parties, got nothing"),
        ("Async.Barrier(0)", "ValueError: parties must be >= 1"),
        ('Async.Barrier("2")', "#Barrier's parties must be an int, got a str"),
    ],
)
def test_barrier_refusals(call: str, sentence: str) -> None:
    assert sentence in _refusal(call)


# --- Queues ---


def test_queue_feeds_a_consumer(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "q = Async.Queue()",
        "[1, 2, 3, None].do(lambda x: q.put_nowait(x))",
        "q.qsize().print()",
        "self.drain(q, []).await_().print()",
        "q.join().await_()",
        "q.empty().print()",
    )
    assert out == "4\n1 2 3\nTrue\n"


def test_queue_put_and_get(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "q = Async.Queue(maxsize=1)",
        "q.maxsize.print()",
        'q.put("a").await_()',
        "q.full().print()",
        "Try(lambda: q.put_nowait(1)).except_(Async.QueueFull, lambda e: e.kind().name()).run().print()",
        "q.get().await_().print()",
        "Try(lambda: q.get_nowait()).except_(Async.QueueEmpty, lambda e: e.kind().name()).run().print()",
    )
    assert out == "1\nTrue\nQueueFull\na\nQueueEmpty\n"


def test_queue_shutdown(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "q = Async.Queue()",
        "q.shutdown()",
        "Try(lambda: q.put_nowait(1)).except_(Async.QueueShutDown, lambda e: e.kind().name()).run().print()",
        "p = Async.Queue()",
        "p.put_nowait(1)",
        "p.shutdown(immediate=True)",
        "p.qsize().print()",
    )
    assert out == "QueueShutDown\n0\n"


def test_lifo_and_priority_queues(capsys: pytest.CaptureFixture[str]) -> None:
    out = _out(
        capsys,
        "l = Async.LifoQueue()",
        "p = Async.PriorityQueue()",
        "[3, 1, 2].do(lambda x: l.put_nowait(x))",
        "[3, 1, 2].do(lambda x: p.put_nowait(x))",
        "l.get_nowait().print()",
        "p.get_nowait().print()",
    )
    assert out == "2\n1\n"


def test_queue_refuses_a_size_of_the_wrong_kind() -> None:
    assert "#Queue's maxsize must be an int, got a str" in _refusal('Async.Queue("1")')


def test_a_dropped_get_warns_under_its_python_name() -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        Interpreter().run_source("Async.Queue().get()\n")
        gc.collect()
    assert "coroutine 'Queue.get' was never awaited" in [
        str(w.message) for w in caught if w.category is RuntimeWarning
    ]


# --- Async as asyncio ---


def test_exceptions_are_attributes(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source(
        "(Async.CancelledError == CancelledError).print()\n"
        "(Async.TimeoutError == TimeoutError).print()\n"
        "Async.BrokenBarrierError.is_subclass(RuntimeError).print()\n"
        "Async.QueueEmpty.is_subclass(Exception).print()\n"
    )
    assert capsys.readouterr().out == "True\nTrue\nTrue\nTrue\n"


_LEFT_OUT = frozenset(
    {
        # Out of this change: an `ExceptionGroup`, threads, the network,
        # subprocesses and the event loop itself.
        "TaskGroup",
        "to_thread",
        "run_coroutine_threadsafe",
        "wrap_future",
        "open_connection",
        "open_unix_connection",
        "start_server",
        "start_unix_server",
        "create_subprocess_exec",
        "create_subprocess_shell",
        "timeout_at",
        "ensure_future",
        "isfuture",
        "iscoroutine",
        "iscoroutinefunction",
        "get_event_loop",
        "get_running_loop",
        "new_event_loop",
        "set_event_loop",
        "get_event_loop_policy",
        "set_event_loop_policy",
        "capture_call_graph",
        "format_call_graph",
        "print_call_graph",
        "create_eager_task_factory",
        "eager_task_factory",
        "future_add_to_awaited_by",
        "future_discard_from_awaited_by",
        "Runner",
        "Timeout",
        "Handle",
        "TimerHandle",
        "Server",
        "AbstractServer",
        "StreamReader",
        "StreamWriter",
        "StreamReaderProtocol",
        "IncompleteReadError",
        "LimitOverrunError",
        "SendfileNotAvailableError",
        "FrameCallGraphEntry",
        "FutureCallGraph",
    }
)


def test_async_answers_asyncio_s_names_but_those_left_out() -> None:
    from poop.types.async_ import Async  # noqa: PLC0415 — a test's local

    public = {
        n
        for n in asyncio.__all__
        if not n.startswith("_")
        and "Loop" not in n
        and "Transport" not in n
        and "Protocol" not in n
    }
    expected = public - _LEFT_OUT
    missing = sorted(n for n in expected if not hasattr(Async, n))
    assert missing == []
