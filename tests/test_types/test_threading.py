import sys
import threading

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.threading_ import ThreadingModule

# What `Threading` leaves out of `threading.__all__`: the hooks that hand a
# program the interpreter's frames (ADR 227).
_LEFT_OUT = {
    "getprofile",
    "gettrace",
    "setprofile",
    "setprofile_all_threads",
    "settrace",
    "settrace_all_threads",
}


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


@pytest.fixture(autouse=True)
def _default_hook() -> object:
    """Each test starts, and leaves, with Python's own way of reporting."""
    yield
    setattr(ThreadingModule, "excepthook", None)  # noqa: B010 — the metaclass restores the default


def test_threading_mirrors_threading_s_all_but_the_tracing_hooks() -> None:
    mirrored = {name for name in vars(ThreadingModule) if is_message(name)}
    assert mirrored == set(threading.__all__) - _LEFT_OUT


def test_threading_is_named_threading(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Threading.name().print()
Threading.Lock().class_name().print()
Threading.Thread().class_name().print()
"""
    assert _printed(source, capsys) == "Threading\nlock\nThread\n"


def test_threading_has_no_instances() -> None:
    assert (
        "TypeError: Threading has no instances — send its functions to the "
        "class, as in Threading.current_thread()"
    ) in _refusal("Threading()")


def test_threading_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Threading = 1")


def test_a_thread_runs_its_block_with_poop_values(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
seen = []
t = Threading.Thread(
    target=lambda a, b=0: seen.append([a.class_name(), b.class_name(), a + b]),
    args=(1,),
    kwargs={"b": 2.5},
)
t.start()
t.join()
seen.print()
t.is_alive().print()
"""
    assert _printed(source, capsys) == "['int', 'float', 3.5]\nFalse\n"


def test_a_subclass_s_run_runs_on_the_thread(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Worker(Threading.Thread):
    def __init__(self, n):
        super().__init__(name="worker")
        self.n = n

    def run(self):
        [self.n, Threading.current_thread().name, Threading.current_thread() == self].print()


w = Worker(7)
w.start()
w.join()
"""
    assert _printed(source, capsys) == "7 worker True\n"


def test_the_program_ends_when_its_threads_do(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
go = Threading.Event()
Threading.Thread(target=lambda: [go.wait(5), "last".print()]).start()
Threading.Timer(0.01, lambda: go.set()).start()
"first".print()
"""
    assert _printed(source, capsys) == "first\nlast\n"


def test_a_thread_s_error_is_reported_as_an_uncaught_one(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """t = Threading.Thread(target=lambda: 1 / 0, name="boom")
t.start()
t.join()
"after".print()
"""
    Interpreter().run_source(source)
    out, err = capsys.readouterr()
    assert out == "after\n"
    assert err.startswith(
        "Exception in thread boom:\nTraceback (most recent call last):\n"
    )
    assert (
        'in <block>\n    t = Threading.Thread(target=lambda: 1 / 0, name="boom")' in err
    )
    assert err.endswith("ZeroDivisionError: division by zero\n")


def test_a_program_replaces_the_hook_with_a_block(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Threading.excepthook = lambda args: [
    args.exc_type.name(), args.exc_value.message(), args.exc_traceback, args.thread.name
].print()
t = Threading.Thread(target=lambda: [].pop(), name="t1")
t.start()
t.join()
"""
    assert _printed(source, capsys) == (
        "IndexError list has no element to remove — it is empty None t1\n"
    )


def test_a_hook_that_fails_is_reported(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Threading.excepthook = lambda args: 1 / 0
Threading.Thread(target=lambda: [].pop()).start()
"""
    Interpreter().run_source(source)
    err = capsys.readouterr().err
    assert err.startswith("Exception in Threading.excepthook:\n")
    assert err.endswith("ZeroDivisionError: division by zero\n")


def test_the_default_hook_can_be_sent_its_arguments(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
args = Threading.ExceptHookArgs([ValueError, "not an error", None, None])
args.exc_type.print()
Threading.excepthook(args)
"""
    out = _printed(source, capsys)
    assert out == "ValueError\n"
    assert capsys.readouterr().err == ""


def test_the_default_hook_prints_a_kind_with_no_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "Threading.excepthook(Threading.ExceptHookArgs([ValueError, None, None, None]))"
    )
    err = capsys.readouterr().err
    assert err == f"Exception in thread {threading.get_ident()}:\nValueError\n"


def test_a_thread_that_ends_the_program_s_way_is_silent(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Quits(Threading.Thread):
    def run(self):
        Argparse.ArgumentParser().parse_args(["--help"])


Quits().start()
"""
    Interpreter().run_source(source)
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize(
    ("source", "printed"),
    [
        ("With(lambda: Threading.Lock()).do(lambda held: held.print())", "True"),
        ("With(lambda: Threading.RLock()).do(lambda held: held.print())", "True"),
        ("With(lambda: Threading.Semaphore(2)).do(lambda held: held.print())", "True"),
        ("With(lambda: Threading.Condition()).do(lambda held: held.print())", "True"),
    ],
)
def test_the_locks_are_entered_with_with(
    source: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(source, capsys) == f"{printed}\n"


def test_a_lock_is_held_and_released(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
lock = Threading.Lock()
lock.acquire().print()
lock.locked().print()
lock.acquire(False).print()
lock.acquire(None).print()
lock.acquire(True, 0.01).print()
lock.release()
lock.locked().print()
r = Threading.RLock()
With(lambda: r).do(lambda _: With(lambda: r).do(lambda _: r.locked().print()))
r.locked().print()
"""
    assert (
        _printed(source, capsys)
        == "True\nTrue\nFalse\nFalse\nFalse\nFalse\nTrue\nFalse\n"
    )


def test_a_lock_keeps_threads_from_racing(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
class Tally(Object):
    def __init__(self):
        self.count = 0
        self.lock = Threading.Lock()

    def bump(self):
        range(100).do(
            lambda _: With(lambda: self.lock).do(
                lambda _: self.set_attr("count", self.count + 1)
            )
        )


tally = Tally()
threads = list(range(4).map(lambda _: Threading.Thread(target=tally.bump)))
threads.do(lambda t: t.start())
threads.do(lambda t: t.join())
tally.count.print()
"""
    assert _printed(source, capsys) == "400\n"


def test_a_condition_wakes_a_waiting_thread(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
cond = Threading.Condition(Threading.Lock())
items = []
consumer = Threading.Thread(
    target=lambda: With(lambda: cond).do(
        lambda _: cond.wait_for(lambda: items.len() > 0, 5).print()
    )
)
consumer.start()
With(lambda: cond).do(lambda _: [items.append(1), cond.notify_all()])
consumer.join()
With(lambda: cond).do(lambda _: [cond.wait(0.01).print(), cond.notify(), cond.notify(2)])
"""
    assert _printed(source, capsys) == "True\nFalse\n"


def test_a_barrier_lets_its_parties_on_together(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
b = Threading.Barrier(2, action=lambda: "all here".print())
[b.parties, b.n_waiting, b.broken].print()
other = Threading.Thread(target=lambda: b.wait())
other.start()
b.wait().class_name().print()
other.join()
b.abort()
b.broken.print()
Try(lambda: b.wait()).except_(Threading.BrokenBarrierError, lambda e: e.kind().print()).run()
b.reset()
b.broken.print()
"""
    assert _printed(source, capsys) == (
        "2 0 False\nall here\nint\nTrue\nBrokenBarrierError\nFalse\n"
    )


def test_a_semaphore_counts_its_holders(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
s = Threading.Semaphore(2)
[s.acquire(), s.acquire(), s.acquire(False), s.acquire(True, 0.01)].print()
s.release(2)
b = Threading.BoundedSemaphore()
Try(lambda: b.release()).except_(ValueError, lambda e: e.print()).run()
"""
    assert _printed(source, capsys) == (
        "True True False False\nValueError: Semaphore released too many times\n"
    )


def test_an_event_is_set_cleared_and_waited_on(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
e = Threading.Event()
[e.is_set(), e.wait(0.01)].print()
e.set()
[e.is_set(), e.wait()].print()
e.clear()
e.is_set().print()
"""
    assert _printed(source, capsys) == "False False\nTrue True\nFalse\n"


def test_a_timer_runs_its_block_once_unless_cancelled(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
t = Threading.Timer(0, lambda who, mark="!": ("hi " + who + mark).print(), ["Ana"], {"mark": "?"})
[t.interval, t.args, t.kwargs, t.finished.is_set()].print()
t.start()
t.join()
t.finished.is_set().print()
late = Threading.Timer(5, lambda: "never".print())
late.start()
late.cancel()
late.join()
late.function.class_name().print()
"""
    assert _printed(source, capsys) == (
        "0 ('Ana',) {'mark': '?'} False\nhi Ana?\nTrue\nblock\n"
    )


def test_each_thread_sees_its_own_local(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
class Counter2(Threading.local):
    def __init__(self, start):
        self.value = start


c = Counter2(10)
c.value = 11
data = Threading.local()
data.x = 1
t = Threading.Thread(target=lambda: [c.value, data.has_attr("x")].print())
t.start()
t.join()
[c.value, data.x].print()
"""
    assert _printed(source, capsys) == "10 False\n11 1\n"


def test_the_threads_are_listed_and_named(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
main = Threading.main_thread()
[main.name, main == Threading.current_thread(), main.daemon].print()
main.print()
[Threading.active_count() >= 1, Threading.enumerate().includes(main)].print()
[Threading.get_ident() == main.ident, Threading.get_native_id() == main.native_id].print()
t = Threading.Thread(daemon=True)
t.name = "renamed"
t.daemon = False
[t.name, t.daemon, t.ident, t.native_id].print()
t.print()
[Threading.TIMEOUT_MAX.class_name(), Threading.ThreadError.name(), Threading.stack_size()].print()
"""
    assert _printed(source, capsys) == (
        "MainThread True False\n"
        f"<Thread(MainThread, started {threading.main_thread().ident})>\n"
        "True True\nTrue True\n"
        "renamed False None None\n"
        "<Thread(renamed, initial)>\n"
        "float RuntimeError 0\n"
    )


def test_a_thread_started_twice_is_refused() -> None:
    source = """
t = Threading.Thread()
t.start()
t.start()
"""
    assert "RuntimeError: threads can only be started once" in _refusal(source)


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            "Threading.Thread().join()",
            "RuntimeError: cannot join thread before it is started",
        ),
        (
            "Threading.current_thread().join()",
            "RuntimeError: cannot join current thread",
        ),
        ("Threading.Lock().release()", "RuntimeError: release unlocked lock"),
        (
            "Threading.RLock().release()",
            "RuntimeError: cannot release un-acquired lock",
        ),
        (
            "Threading.Condition().wait()",
            "RuntimeError: cannot wait on un-acquired lock",
        ),
        (
            "Threading.Condition().notify()",
            "RuntimeError: cannot notify on un-acquired lock",
        ),
        (
            "Threading.Lock().acquire(False, 1)",
            "ValueError: can't specify a timeout for a non-blocking call",
        ),
        (
            "Threading.Lock().acquire(True, -5)",
            "ValueError: timeout value must be a non-negative number",
        ),
        (
            "Threading.Lock().acquire(True, 1e10)",
            "OverflowError: timeout is longer than Threading.TIMEOUT_MAX seconds",
        ),
        ("Threading.Semaphore(-1)", "ValueError: semaphore initial value must be >= 0"),
        ("Threading.Barrier(0)", "ValueError: parties must be >= 1"),
        ("Threading.stack_size(1)", "ValueError: size must be at least"),
        (
            "Threading.main_thread().daemon = True",
            "RuntimeError: cannot set daemon status of active thread",
        ),
    ],
)
def test_python_s_refusals_are_raised_as_their_mirrors(
    source: str, sentence: str
) -> None:
    assert sentence in _refusal(source)


def test_a_subclass_that_skips_the_initializer_is_refused() -> None:
    source = """
class Lazy(Threading.Thread):
    def __init__(self):
        self.n = 1


Lazy().start()
"""
    assert (
        "RuntimeError: #start was sent to a Lazy whose initializer never ran — "
        "a subclass's initializer must send the one it inherits"
    ) in _refusal(source)


def test_the_iterators_threads_share(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
it = Threading.serialize_iterator([1, 2, 3])
[it.has_next(), it.next(), it.next(0)].print()
list(it).print()
it.next("done").print()
pair = Threading.concurrent_tee(range(2), 3)
[pair.len(), list(pair.at(0)), list(pair.at(2))].print()
make = Threading.synchronized_iterator(lambda n: range(n))
made = make(3)
[made.class_name(), list(made)].print()
"""
    assert _printed(source, capsys) == (
        "True 1 2\n3\ndone\n3 [0, 1] [0, 1]\nserialize_iterator [0, 1, 2]\n"
    )


def test_a_serialized_iterator_hands_each_element_to_one_thread(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
it = Threading.serialize_iterator(range(400))
taken = []
take = lambda: (lambda: it.has_next()).while_true(lambda: taken.append(it.next(None)))
threads = list(range(4).map(lambda _: Threading.Thread(target=take)))
threads.do(lambda t: t.start())
threads.do(lambda t: t.join())
(taken.filter(lambda x: x.is_none().not_()).sorted() == list(range(400))).print()
"""
    assert _printed(source, capsys) == "True\n"


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ("Threading.Thread(target=5)", "#Thread expects a block, got an int"),
        (
            "Threading.Thread(group=1)",
            "AssertionError: #Thread's group must be none, got an int",
        ),
        ("Threading.Thread(args=5)", "#Thread expects a collection, got an int"),
        ("Threading.Thread(kwargs=5)", "#Thread's kwargs must be a dict, got an int"),
        (
            "Threading.Thread(kwargs={1: 2})",
            "#Thread's kwargs must name parameters with a str, got an int",
        ),
        (
            "Threading.Thread(daemon='yes')",
            "#Thread's daemon must be a bool, got a str",
        ),
        (
            "Threading.Thread(context=1)",
            "#Thread's context must be a Context or none, got an int",
        ),
        ("Threading.Thread().join('a')", "#join expects a real number, got a str"),
        (
            "Threading.Thread().daemon = 'a'",
            "#daemon's value must be a bool, got a str",
        ),
        (
            "Threading.Lock().acquire('yes')",
            "#acquire's blocking must be a bool, got a str",
        ),
        (
            "Threading.Condition(5)",
            "#Condition's lock must be a Lock, an RLock or none, got an int",
        ),
        ("Threading.Condition().wait_for(5)", "#wait_for expects a block, got an int"),
        ("Threading.Barrier()", "#Barrier expects parties, got nothing"),
        ("Threading.Timer()", "#Timer expects an interval, got nothing"),
        ("Threading.Timer(1, 5)", "#Timer expects a block, got an int"),
        (
            "Threading.ExceptHookArgs()",
            "#ExceptHookArgs expects its four fields, got nothing",
        ),
        ("Threading.ExceptHookArgs([1])", "#ExceptHookArgs expects four fields, got 1"),
        (
            "Threading.excepthook(5)",
            "#excepthook expects an ExceptHookArgs, got an int",
        ),
        ("Threading.excepthook = 5", "#excepthook expects a block, got an int"),
        (
            "Threading.serialize_iterator()",
            "#serialize_iterator expects a collection, got nothing",
        ),
        (
            "Threading.concurrent_tee()",
            "#concurrent_tee expects a collection, got nothing",
        ),
        (
            "Threading.concurrent_tee([], -1)",
            "ValueError: n must be a non-negative integer",
        ),
        (
            "Threading.synchronized_iterator(5)",
            "#synchronized_iterator expects a block, got an int",
        ),
        (
            "Threading.concurrent_tee([1]).at(0).class_()()",
            "concurrent_tee has no constructor — Threading.concurrent_tee answers one",
        ),
        ("Threading.TIMEOUT_MAX = 1", "Threading is a POOP builtin"),
    ],
)
def test_wrong_kinds_are_refused_in_poop_s_words(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


def test_a_thread_runs_in_the_context_it_is_given(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
user = Contextvars.ContextVar("user", default="nobody")
ctx = Contextvars.Context()
ctx.run(lambda: user.set("ana"))
t = Threading.Thread(target=lambda: user.get().print(), context=ctx)
t.start()
t.join()
user.get().print()
"""
    assert _printed(source, capsys) == "ana\nnobody\n"


_SHARED = """
go = lambda it: (lambda errors, got: (lambda threads: (
    threads.do(lambda t: t.start()),
    threads.do(lambda t: t.join()),
    (got.len(), errors).print(),
))(list(range(4).map(lambda t: Threading.Thread(target=lambda: range(2000).do(
    lambda i: Try(lambda: got.append(it.next()))
    .except_(Exception, lambda e: errors.append(e.repr())).run()
))))))([], [])
go({iterator})
"""


@pytest.mark.parametrize(
    "iterator",
    [
        "Itertools.count()",
        "range(10000).map(lambda x: x + 1)",
        "range(10000).filter(lambda x: True)",
        "range(10000).enumerate()",
        "range(10000).zip(range(10000))",
        "Itertools.pairwise(range(10000))",
        "Itertools.chain.from_iterable(range(10000).map(lambda n: [n]))",
        "Itertools.groupby(range(10000))",
        pytest.param(
            "Re.finditer('a', 'a' * 10000)",
            marks=pytest.mark.skipif(
                not sys._is_gil_enabled(),
                reason="CPython's own scanner refuses a second thread there",
            ),
        ),
        "Struct.iter_unpack('b', b'a' * 10000)",
    ],
)
def test_threads_share_an_iterator(
    iterator: str, capsys: pytest.CaptureFixture[str]
) -> None:
    interval = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        Interpreter().run_source(_SHARED.replace("{iterator}", iterator))
    finally:
        sys.setswitchinterval(interval)
    assert capsys.readouterr().out == "8000 []\n"


@pytest.mark.parametrize(
    "seconds", ['Decimal("0.01")', "Fraction(1, 100)", "Soon()", "0.01", "0"]
)
def test_a_wait_takes_any_real_number(
    seconds: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
class Soon:
    def __float__(self):
        return 0.01

(
    Threading.Semaphore(0).acquire(timeout={seconds}),
    Threading.Event().wait({seconds}),
    Threading.Lock().acquire(timeout={seconds}),
    Try(lambda: Queue.Queue().get(timeout={seconds}))
    .except_(Queue.Empty, lambda e: "empty")
    .run(),
).print()
"""
    assert _printed(source, capsys) == "False False True empty\n"


def test_a_wait_refuses_what_is_no_number() -> None:
    source = 'Threading.Event().wait("1")'
    assert "#wait expects a real number, got a str" in _refusal(source)


def test_what_a_thread_s_hook_is_handed_shows_its_fields(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "Threading.ExceptHookArgs([1, 2, None, None]).repr().print()"
    assert _printed(source, capsys) == (
        "ExceptHookArgs(exc_type=1, exc_value=2, exc_traceback=None, thread=None)\n"
    )


def test_a_condition_tells_if_its_lock_is_held(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "lock = Threading.Lock()\n"
        "c = Threading.Condition(lock)\n"
        "c.locked().print()\n"
        "With(lambda: c).do(lambda _: (c.locked(), lock.locked()).print())\n"
        "c.locked().print()\n"
    )
    assert _printed(source, capsys) == "False\nTrue True\nFalse\n"
