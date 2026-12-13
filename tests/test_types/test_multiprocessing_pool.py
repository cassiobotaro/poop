"""`Multiprocessing.Pool`: forked workers that run a block over many arguments (ADR 332)."""

import multiprocessing
import os
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types import mirrors
from poop.types.block import Block
from poop.types.multiprocessing_pool import _carried, _raised

if TYPE_CHECKING:
    from collections.abc import Iterator


@pytest.fixture(autouse=True)
def _start_method() -> Iterator[None]:
    """Each test leaves the start method as it found it."""
    saved = multiprocessing.get_start_method(allow_none=True)
    yield
    multiprocessing.set_start_method(saved, force=True)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_map_starmap_and_apply_answer_as_pythons(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "p = Multiprocessing.Pool(3)\n"
        "p.map(lambda n: n * n, range(10)).print()\n"
        "p.map(lambda n: n, range(10), chunksize=3).print()\n"
        "p.map(lambda n: n, []).repr().print()\n"
        "p.starmap(lambda a, b: a + b, [(1, 2), (3, 4)]).print()\n"
        'p.apply(lambda a, b=0: a * b, (3,), {"b": 5}).print()\n'
        "p.apply(lambda: 7).print()\n",
        capsys,
    )
    assert printed == "0 1 4 9 16 25 36 49 64 81\n0 1 2 3 4 5 6 7 8 9\n[]\n3 7\n15\n7\n"


def test_imap_answers_in_order_and_imap_unordered_as_they_come(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "p = Multiprocessing.Pool(2)\n"
        "it = p.imap(lambda n: n + 1, range(5))\n"
        "it.class_().name().print()\n"
        "list(it).print()\n"
        "list(p.imap_unordered(lambda n: n + 1, range(5))).sorted().print()\n"
        "p.close()\np.join()\n",
        capsys,
    )
    assert printed == "IMapIterator\n1 2 3 4 5\n1 2 3 4 5\n"


def test_an_async_call_answers_a_result_whose_callback_runs_first(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "p = Multiprocessing.Pool(2)\n"
        "r = p.map_async(lambda n: n * 2, [1, 2, 3], callback=lambda v: v.print())\n"
        "r.get(timeout=30).print()\n"
        "r.ready().print()\nr.successful().print()\nr.class_().name().print()\n"
        "s = p.starmap_async(lambda a, b: a - b, [(5, 1)])\n"
        "s.wait()\ns.get().print()\n"
        "a = p.apply_async(lambda x: x, (9,))\n"
        "a.get().print()\na.class_().name().print()\na.print()\n"
        "p.close()\np.join()\n",
        capsys,
    )
    assert printed == (
        "2 4 6\n2 4 6\nTrue\nTrue\nMapResult\n4\n9\nApplyResult\n<ApplyResult>\n"
    )


def test_a_workers_error_is_raised_again_with_its_class(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "p = Multiprocessing.Pool(2)\n"
        "Try(lambda: p.map(lambda n: 1 // n, [1, 0, 2])).except_("
        "ZeroDivisionError, lambda e: e.message().print()).run()\n"
        "class Oops(Exception):\n    pass\n"
        'Try(lambda: p.apply(lambda: Oops("mine", 2).raise_())).except_('
        "Oops, lambda e: e.message().print()).run()\n"
        "Try(lambda: list(p.imap(lambda n: 1 // n, [0]))).except_("
        'ZeroDivisionError, lambda e: "in order".print()).run()\n'
        "Try(lambda: list(p.imap_unordered(lambda n: 1 // n, [0]))).except_("
        'ZeroDivisionError, lambda e: "as they come".print()).run()\n'
        "e = p.apply_async(lambda: 1 // 0, error_callback=lambda e: e.class_().name().print())\n"
        "e.wait()\ne.successful().print()\n"
        'Try(lambda: e.get()).except_(ZeroDivisionError, lambda x: "get raised".print()).run()\n',
        capsys,
    )
    assert printed == (
        "division by zero\n('mine', 2)\nin order\nas they come\n"
        "ZeroDivisionError\nFalse\nget raised\n"
    )


def test_an_answer_that_does_not_pickle_is_raised(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "Try(lambda: Multiprocessing.Pool(1).apply(lambda: lambda: 1)).except_("
        "Pickle.PicklingError, lambda e: e.class_().name().print()).run()\n",
        capsys,
    )
    assert printed == "PicklingError\n"


def test_the_initializer_runs_in_each_worker(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "With(lambda: Multiprocessing.Pool(2, initializer=lambda v: "
        'Os.environ.at_put("POOP_POOL", v), initargs=("ready",))).do('
        'lambda p: p.map(lambda n: Os.environ.at("POOP_POOL"), [1, 2]).print())\n'
        'Os.environ.includes("POOP_POOL").print()\n',
        capsys,
    )
    assert printed == "ready ready\nFalse\n"


def test_a_closed_pool_takes_no_work_and_joins(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "p = Multiprocessing.Pool(2)\n"
        "p.print()\n"
        "Try(lambda: p.join()).except_(ValueError, lambda e: e.message().print()).run()\n"
        "it = p.imap(lambda n: n, [1])\n"
        "r = p.map_async(lambda n: n, [1])\n"
        "p.close()\np.close()\n"
        "Try(lambda: p.map(lambda n: n, [1])).except_(ValueError, lambda e: e.message().print()).run()\n"
        "Try(lambda: With(lambda: p).do(lambda q: q)).except_(ValueError, lambda e: e.message().print()).run()\n"
        "p.join()\np.print()\nr.get().print()\n"
        "t = Multiprocessing.get_context('fork').Pool(1)\n"
        "t.terminate()\nt.print()\n",
        capsys,
    )
    assert printed == (
        "<multiprocessing.pool.Pool state=RUN pool_size=2>\n"
        "Pool is still running\nPool not running\nPool not running\n"
        "<multiprocessing.pool.Pool state=CLOSE pool_size=2>\n1\n"
        "<multiprocessing.pool.Pool state=TERMINATE pool_size=1>\n"
    )


def test_terminate_stops_the_workers_of_a_call_still_running(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "p = Multiprocessing.Pool(1)\n"
        "r = p.apply_async(lambda: Time.sleep(30))\n"
        "p.terminate()\n"
        "Try(lambda: r.get(timeout=30)).except_(Multiprocessing.ProcessError, "
        "lambda e: e.message().print()).run()\n",
        capsys,
    )
    assert printed.startswith("a worker of the pool ended with exit code -15")


def test_a_result_not_ready_says_so(capsys: pytest.CaptureFixture[str]) -> None:
    printed = _printed(
        "p = Multiprocessing.Pool(1)\n"
        "r = p.apply_async(lambda: Time.sleep(2))\n"
        "Try(lambda: r.successful()).except_(ValueError, lambda e: e.message().print()).run()\n"
        "Try(lambda: r.get(timeout=0.01)).except_(Multiprocessing.TimeoutError, "
        'lambda e: "timed out".print()).run()\n'
        "r.ready().print()\np.terminate()\n",
        capsys,
    )
    assert printed == "<ApplyResult> not ready\ntimed out\nFalse\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Multiprocessing.Pool(0)", "Number of processes must be at least 1"),
        ('Multiprocessing.Pool("2")', "#Pool's processes must be an int, got a str"),
        (
            "Multiprocessing.Pool(1, initializer=5)",
            "#Pool's initializer must be a block or none, got an int",
        ),
        (
            "Multiprocessing.Pool(1, maxtasksperchild=0)",
            "maxtasksperchild must be a positive int or None",
        ),
        ("Multiprocessing.Pool(1).map(5, [1])", "#map expects func"),
        (
            "Multiprocessing.Pool(1).map(lambda n: n, [1], chunksize=0)",
            "Chunksize must be 1+, not 0",
        ),
        (
            'Multiprocessing.Pool(1, context=Multiprocessing.get_context("spawn"))',
            "a 'spawn' pool is sent its tasks pickled, and a block does not pickle",
        ),
        (
            "Multiprocessing.Pool(1).map_async(lambda n: n, [1], callback=5)",
            "#map_async's callback must be a block or none, got an int",
        ),
        (
            "Multiprocessing.Pool(1).apply_async(lambda: 1).class_()()",
            "ApplyResult has no constructor — a pool's _async messages answer one",
        ),
    ],
)
def test_a_wrong_argument_is_refused_in_poops_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)


def test_maxtasksperchild_is_taken() -> None:
    Interpreter().run_source("Multiprocessing.Pool(1, maxtasksperchild=2).terminate()")


def test_a_worker_that_dies_is_reported() -> None:
    assert "a worker of the pool ended with exit code 7 before it answered" in _refusal(
        "Multiprocessing.Pool(1).apply(lambda: Os.execv('/bin/sh', ['sh', '-c', 'exit 7']))"
    )


def test_a_carried_error_whose_class_is_gone_is_a_runtime_error() -> None:
    class Gone(Exception):
        pass

    data = _carried(Gone("bye"))
    del Gone
    import gc  # noqa: PLC0415 — only this test collects

    gc.collect()
    raised = _raised(data)
    assert isinstance(raised, mirrors.RuntimeError)
    assert "Gone: bye" in str(raised)


def test_a_carried_error_its_class_cannot_rebuild_is_a_runtime_error() -> None:
    class Strict(Exception):
        def __init__(self, a: object, b: object) -> None:
            super().__init__(f"{a}-{b}")

    raised = _raised(_carried(Strict(1, 2)))
    assert isinstance(raised, mirrors.RuntimeError)
    assert str(raised).endswith("Strict: 1-2")


def test_a_carried_error_whose_arguments_do_not_pickle_takes_its_message() -> None:
    error = ValueError(Block(lambda: 1))
    assert str(_raised(_carried(error))) == str(error)


def test_a_pool_has_a_worker_for_each_cpu_by_default(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed("Multiprocessing.Pool().print()\n", capsys)
    assert (
        printed
        == f"<multiprocessing.pool.Pool state=RUN pool_size={os.process_cpu_count()}>\n"
    )


def test_an_imap_read_after_terminate_says_so() -> None:
    assert "the pool was terminated before it answered" in _refusal(
        "p = Multiprocessing.Pool(1)\n"
        "it = p.imap(lambda n: Time.sleep(30), [1])\n"
        "p.terminate()\nlist(it)\n"
    )
