import concurrent.futures

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter

_LEFT_OUT = {"InterpreterPoolExecutor", "thread", "process", "interpreter"}


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_futures_mirrors_every_name_of_python_s_module_but_the_interpreter_pool() -> (
    None
):
    from poop.types.concurrent_futures import FuturesModule  # noqa: PLC0415 — the class itself, to list it

    public = set(concurrent.futures.__all__)
    assert {n for n in public - _LEFT_OUT if not hasattr(FuturesModule, n)} == set()
    assert {n for n in _LEFT_OUT if hasattr(FuturesModule, n)} == set()


def test_a_thread_pool_runs_blocks(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
cf = Concurrent.futures
With(lambda: cf.ThreadPoolExecutor(max_workers=2)).do(
    lambda ex: list(ex.map(lambda x, y: x * y, [1, 2, 3], [10, 20, 30])).repr().print()
)
seen = []
ex = cf.ThreadPoolExecutor(2, "worker", lambda tag: seen.append(tag), ["ready"])
f = ex.submit(lambda a, b=0: a + b, 2, b=3)
f.result(timeout=5).print()
f.done().print()
f.running().print()
f.cancelled().print()
f.exception().print()
f.add_done_callback(lambda fut: ("callback " + fut.result().repr()).print())
f.print()
ex.shutdown(wait=True, cancel_futures=False)
seen.at(0).print()
"""
    out = _printed(source, capsys)
    assert out.startswith(
        "[10, 40, 90]\n5\nTrue\nFalse\nFalse\nNone\ncallback 5\n<Future at "
    )
    assert out.endswith("ready\n")


def test_an_error_in_a_block_raises_again_from_result(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
cf = Concurrent.futures
ex = cf.ThreadPoolExecutor()
g = ex.submit(lambda: 1 // 0)
Try(lambda: g.result()).except_(ZeroDivisionError, lambda e: e.message().print()).run()
g.exception().kind().print()
ex.shutdown()
"""
    assert _printed(source, capsys) == "division by zero\nZeroDivisionError\n"


def test_wait_and_as_completed_answer_the_program_s_futures(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
cf = Concurrent.futures
ex = cf.ThreadPoolExecutor()
f = ex.submit(lambda: 1)
g = ex.submit(lambda: 2)
done = cf.wait([f, g], return_when=cf.ALL_COMPLETED)
done.done.len().print()
done.not_done.len().print()
done.done.includes(f).print()
list(cf.as_completed([f, g], timeout=5)).len().print()
first = cf.wait([f], 5, cf.FIRST_COMPLETED)
first.done.len().print()
ex.shutdown()
"""
    assert _printed(source, capsys) == "2\n0\nTrue\n2\n1\n"


def test_a_process_pool_runs_each_call_in_a_forked_child(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
cf = Concurrent.futures
p = cf.ProcessPoolExecutor(max_workers=2, initializer=lambda: None)
list(p.map(lambda x: x * x, [1, 2, 3, 4])).repr().print()
(p.submit(lambda: Os.getpid()).result() == Os.getpid()).print()
k = p.submit(lambda: [1, 2].at(5))
Try(lambda: k.result()).except_(IndexError, lambda e: e.kind().print()).run()
p.shutdown()
With(lambda: cf.ProcessPoolExecutor(mp_context=Multiprocessing.get_context("fork"))).do(
    lambda q: q.submit(lambda: "child").result().print()
)
"""
    assert _printed(source, capsys) == "[1, 4, 9, 16]\nFalse\nIndexError\nchild\n"


def test_a_child_that_dies_breaks_the_pool(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
cf = Concurrent.futures
p = cf.ProcessPoolExecutor()
f = p.submit(lambda: Os.kill(Os.getpid(), Signal.SIGKILL))
Try(lambda: f.result()).except_(cf.BrokenExecutor, lambda e: e.kind().print()).run()
"""
    assert _printed(source, capsys) == "BrokenProcessPool\n"


def test_a_future_is_built_set_and_cancelled_as_python_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
cf = Concurrent.futures
fut = cf.Future()
fut.set_running_or_notify_cancel().print()
fut.set_result(7)
fut.result().print()
Try(lambda: fut.set_result(8)).except_(cf.InvalidStateError, lambda e: e.kind().print()).run()
bad = cf.Future()
bad.set_exception(ValueError("no"))
bad.exception().message().print()
c = cf.Future()
c.cancel().print()
Try(lambda: c.result()).except_(cf.CancelledError, lambda e: e.kind().print()).run()
slow = cf.Future()
Try(lambda: slow.result(timeout=0.01)).except_(TimeoutError, lambda e: e.kind().print()).run()
cf.TimeoutError.is_identical(TimeoutError).print()
"""
    assert _printed(source, capsys) == (
        "True\n7\nInvalidStateError\nno\nTrue\nCancelledError\nTimeoutError\nTrue\n"
    )


def test_a_program_s_executor_answers_submit_and_inherits_map(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Now(Concurrent.futures.Executor):
    def submit(self, fn, *args):
        fut = Concurrent.futures.Future()
        fut.set_result(fn(*args))
        return fut

With(lambda: Now()).do(lambda ex: list(ex.map(lambda x: x + 1, [1, 2])).repr().print())
Try(lambda: Concurrent.futures.Executor().submit(lambda: 1)).except_(
    NotImplementedError, lambda e: e.message().print()
).run()
"""
    assert (
        _printed(source, capsys)
        == "[2, 3]\nExecutor#submit is the subclass's to answer\n"
    )


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            "Concurrent()",
            "Concurrent has no instances — send its module's classes messages, as in Concurrent.futures.ThreadPoolExecutor()",
        ),
        (
            "Concurrent.futures()",
            "Concurrent.futures has no instances — send its functions to the class, as in Concurrent.futures.wait(fs)",
        ),
        (
            'Concurrent.futures.ThreadPoolExecutor("2")',
            "#ThreadPoolExecutor's max_workers must be an int, got a str",
        ),
        (
            "Concurrent.futures.ThreadPoolExecutor(thread_name_prefix=3)",
            "#ThreadPoolExecutor's thread_name_prefix must be a str, got an int",
        ),
        (
            "Concurrent.futures.ThreadPoolExecutor().submit(3)",
            "#submit expects a block",
        ),
        (
            "Concurrent.futures.ThreadPoolExecutor().shutdown(wait='x')",
            "#shutdown's wait must be a bool, got a str",
        ),
        (
            "Concurrent.futures.ProcessPoolExecutor(0)",
            "max_workers must be greater than 0",
        ),
        (
            'Concurrent.futures.ProcessPoolExecutor(mp_context=Multiprocessing.get_context("spawn"))',
            "a block does not pickle",
        ),
        ("Concurrent.futures.wait([3])", "#wait waits on futures, got an int"),
        (
            'Concurrent.futures.wait([], return_when="SOON")',
            "#wait's return_when must be FIRST_COMPLETED, FIRST_EXCEPTION or ALL_COMPLETED, got SOON",
        ),
        (
            "Concurrent.futures.Future().result(timeout='x')",
            "#result's timeout must be a number, got a str",
        ),
        (
            "Concurrent.futures.Future().set_exception(3)",
            "#set_exception takes an exception, got an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


def test_what_wait_answers_shows_its_two_fields(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "Concurrent.futures.wait([]).repr().print()"
    native = concurrent.futures.wait([])
    assert _printed(source, capsys) == f"{native!r}\n"
