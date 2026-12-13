import queue

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.queue_ import QueueModule


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_queue_mirrors_every_name_of_queue_s_all() -> None:
    mirrored = {name for name in vars(QueueModule) if is_message(name)}
    assert mirrored == set(queue.__all__)


def test_queue_is_named_queue(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Queue.name().print()
Queue.Queue().class_name().print()
Queue.SimpleQueue().class_name().print()
"""
    assert _printed(source, capsys) == "Queue\nQueue\nSimpleQueue\n"


def test_queue_has_no_instances() -> None:
    assert (
        "TypeError: Queue has no instances — build one of its queues, "
        "as in Queue.Queue()"
    ) in _refusal("Queue()")


def test_queue_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Queue = 1")


@pytest.mark.parametrize(
    ("kind", "order"),
    [("Queue", "3 1 2"), ("LifoQueue", "2 1 3"), ("PriorityQueue", "1 2 3")],
)
def test_each_queue_hands_out_in_its_order(
    kind: str, order: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
q = Queue.{kind}()
[3, 1, 2].do(lambda n: q.put(n))
q.qsize().print()
[q.get(), q.get_nowait(), q.get()].print()
q.empty().print()
"""
    assert _printed(source, capsys) == f"3\n{order}\nTrue\n"


def test_items_are_poop_values(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
q = Queue.Queue()
q.put([1, 2])
q.put_nowait("a")
q.get().class_name().print()
q.get().upper().print()
"""
    assert _printed(source, capsys) == "list\nA\n"


@pytest.mark.parametrize(
    "call", ["get(False)", "get(False, 5)", "get(True, 0.01)", "get_nowait()"]
)
@pytest.mark.parametrize("kind", ["Queue", "SimpleQueue"])
def test_an_empty_queue_raises_empty_when_it_does_not_wait(
    kind: str, call: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
q = Queue.{kind}()
Try(lambda: q.{call}).except_(Queue.Empty, lambda e: e.kind().print()).run()
"""
    assert _printed(source, capsys) == "Empty\n"


@pytest.mark.parametrize(
    "call", ["put(3, False)", "put(3, True, 0.01)", "put_nowait(3)"]
)
def test_a_full_queue_raises_full_when_it_does_not_wait(
    call: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
q = Queue.Queue(2)
q.put(1)
q.put(2)
q.full().print()
q.maxsize.print()
Try(lambda: q.{call}).except_(Queue.Full, lambda e: e.kind().print()).run()
"""
    assert _printed(source, capsys) == "True\n2\nFull\n"


@pytest.mark.parametrize("kind", ["Queue", "SimpleQueue"])
def test_get_waits_until_another_thread_puts(
    kind: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
q = Queue.{kind}()
Threading.Timer(0.05, lambda: q.put("late")).start()
q.get().print()
Threading.Timer(0.05, lambda: q.put("later")).start()
q.get(True, 10).print()
"""
    assert _printed(source, capsys) == "late\nlater\n"


def test_put_waits_until_another_thread_takes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
q = Queue.Queue(1)
q.put("first")
taken = []
Threading.Timer(0.05, lambda: taken.append(q.get())).start()
q.put("second")
q.get().print()
taken.print()
"""
    assert _printed(source, capsys) == "second\nfirst\n"


def test_an_uncaught_empty_is_reported_by_its_name() -> None:
    assert "Empty" in _refusal("Queue.Queue().get(False)")


def test_join_answers_once_every_task_is_done(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
q = Queue.Queue()
q.join().print()
q.put("a")
q.get()
q.task_done()
q.join().print()
"""
    assert _printed(source, capsys) == "None\nNone\n"


def test_join_waits_for_a_worker_s_task_done(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
q = Queue.Queue()
done = []
work = lambda: Threading.Thread(target=lambda: [done.append(q.get()), q.task_done()], daemon=True).start()
[1, 2, 3].do(lambda n: q.put(n))
[1, 2, 3].do(lambda _: work())
q.join()
done.sorted().print()
"""
    assert _printed(source, capsys) == "1 2 3\n"


def test_a_timeout_too_long_for_the_clock_is_refused() -> None:
    assert (
        "OverflowError: timeout is longer than Threading.TIMEOUT_MAX seconds"
    ) in _refusal("Queue.Queue().get(True, 1e300)")


def test_task_done_more_than_put_is_refused() -> None:
    assert "ValueError: #task_done was sent more times than items were put" in _refusal(
        "Queue.Queue().task_done()"
    )


def test_a_shut_down_queue_refuses_puts_and_drains(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
q = Queue.Queue()
q.put(1)
q.shutdown()
Try(lambda: q.put(2)).except_(Queue.ShutDown, lambda e: e.kind().print()).run()
q.get().print()
Try(lambda: q.get()).except_(Queue.ShutDown, lambda e: e.kind().print()).run()
"""
    assert _printed(source, capsys) == "ShutDown\n1\nShutDown\n"


def test_an_immediate_shutdown_empties_the_queue(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
q = Queue.Queue()
q.put(1)
q.shutdown(True)
q.qsize().print()
q.join().print()
"""
    assert _printed(source, capsys) == "0\nNone\n"


def test_the_exceptions_are_caught_as_exception(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Try(lambda: Queue.Queue().get(False)).except_(Exception, lambda e: "caught".print()).run()
"""
    assert _printed(source, capsys) == "caught\n"


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ('Queue.Queue("2")', "TypeError: #Queue's maxsize must be an int, got a str"),
        ('Queue.Queue().get("x")', "TypeError: #get's block must be a bool, got a str"),
        (
            'Queue.Queue().put(1, True, "x")',
            "TypeError: #put expects a real number, got a str",
        ),
        (
            "Queue.SimpleQueue().get(True, -1)",
            "ValueError: #get's timeout must be non-negative, got -1",
        ),
        (
            "Queue.Queue().shutdown('yes')",
            "TypeError: #shutdown's immediate must be a bool, got a str",
        ),
    ],
)
def test_wrong_kinds_are_refused_in_poop_s_words(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


def test_a_simple_queue_counts_what_it_holds(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
q = Queue.SimpleQueue()
q.empty().print()
q.put_nowait("a")
q.put("b", False)
q.qsize().print()
[q.get(), q.get_nowait()].print()
"""
    assert _printed(source, capsys) == "True\n2\na b\n"
