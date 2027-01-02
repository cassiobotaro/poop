import multiprocessing
from typing import TYPE_CHECKING, cast

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.executor import execute, remember_source
from poop.interpreter import Interpreter
from poop.types import mirrors
from poop.types._selectors import is_message
from poop.types.multiprocessing_ import (
    BufferTooShort,
    MultiprocessingModule,
    Process,
    ProcessError,
    _answer,
    _child,
)
from poop.types.multiprocessing_ import TimeoutError as ProcessTimeoutError
from poop.types.queue_ import Empty, Full

if TYPE_CHECKING:
    from collections.abc import Iterator

# What `Multiprocessing` leaves out of `multiprocessing.__all__` (ADR 229):
# the logger is `logging`'s, and the rest configure the pickling or the
# interpreter a "spawn" child starts with, which never runs a block.
_LEFT_OUT = {
    "allow_connection_pickling",
    "get_logger",
    "log_to_stderr",
    "reducer",
    "set_executable",
    "set_forkserver_preload",
}


@pytest.fixture(autouse=True)
def _start_method() -> Iterator[None]:
    """Each test leaves the start method as it found it, and no process running.

    A program waits for its processes as it ends. Here the next test would find
    one still running among its `active_children`.
    """
    saved = multiprocessing.get_start_method(allow_none=True)
    yield
    for child in multiprocessing.active_children():
        child.join(10)
    multiprocessing.set_start_method(saved, force=True)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _namespace(source: str) -> dict[str, object]:
    """The globals `source` leaves behind, for a test that reaches into them."""
    interpreter = Interpreter()
    namespace = interpreter.new_namespace()
    remember_source(namespace, "<string>", source)
    execute(
        interpreter.transform_source(source), filename="<string>", namespace=namespace
    )
    return namespace


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_multiprocessing_mirrors_all_but_what_adr_312_leaves_out() -> None:
    mirrored = {name for name in vars(MultiprocessingModule) if is_message(name)}
    assert mirrored == set(multiprocessing.__all__) - _LEFT_OUT


def test_multiprocessing_is_named_multiprocessing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Multiprocessing.name().print()
Multiprocessing.Process().class_name().print()
Multiprocessing.get_context("fork").Process().class_name().print()
Multiprocessing.get_context("spawn").class_name().print()
Multiprocessing.Lock().class_name().print()
"""
    assert _printed(source, capsys) == (
        "Multiprocessing\nProcess\nForkProcess\nSpawnContext\nLock\n"
    )


def test_multiprocessing_has_no_instances() -> None:
    assert (
        "TypeError: Multiprocessing has no instances — send its functions to "
        'the class, as in Multiprocessing.get_context("fork")'
    ) in _refusal("Multiprocessing()")


def test_multiprocessing_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Multiprocessing = 1")


def test_a_fork_process_runs_its_block_and_sends_poop_values_back(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
ctx = Multiprocessing.get_context("fork")
q = ctx.Queue()
p = ctx.Process(
    target=lambda q, n, extra=0: q.put([n * n + extra, Multiprocessing.current_process().name, {"k": (1, 2.5)}]),
    args=(q, 7),
    kwargs={"extra": 1},
    name="squarer",
)
p.pid.print()
p.start()
got = q.get(timeout=10)
p.join()
[got].print()
got.at(2).class_name().print()
[p.exitcode, p.is_alive(), p.pid.class_name()].print()
"""
    assert _printed(source, capsys) == (
        "None\n[50, 'squarer', {'k': (1, 2.5)}]\ndict\n0 False int\n"
    )


def test_a_subclass_s_run_runs_in_the_child(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Worker(Multiprocessing.Process):
    def __init__(self, conn):
        super().__init__(daemon=True)
        self.conn = conn

    def run(self):
        self.conn.send(["from", self.class_name(), Multiprocessing.parent_process().name])

Multiprocessing.set_start_method("fork", force=True)
mine, theirs = Multiprocessing.Pipe()
w = Worker(theirs)
w.daemon.print()
w.start()
mine.poll(10).print()
[mine.recv()].print()
w.join()
"""
    assert _printed(source, capsys) == (
        "True\nTrue\n['from', 'Worker', 'MainProcess']\n"
    )


def test_a_child_s_error_is_reported_in_poop_s_words(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
bad = Multiprocessing.get_context("fork").Process(target=lambda: 1 / 0, name="bad")
bad.start()
bad.join()
bad.exitcode.print()
"""
    assert _printed(source, capsys) == "1\n"


@pytest.mark.parametrize(
    ("code", "status", "printed"),
    [("3", "3", ""), ("0", "0", ""), ("'child msg'", "1", "child msg\n")],
)
def test_exit_in_a_child_ends_it_as_python_s_does(
    code: str, status: str, printed: str, capfd: pytest.CaptureFixture[str]
) -> None:
    source = f"""
p = Multiprocessing.get_context("fork").Process(target=lambda: exit({code}))
p.start()
p.join()
p.exitcode.print()
"""
    Interpreter().run_source(source)
    out, err = capfd.readouterr()
    assert (out, err) == (f"{status}\n", printed)


def test_the_child_s_report_is_poop_s(capsys: pytest.CaptureFixture[str]) -> None:
    # What a child runs, run here, where the report can be read.
    source = """
bad = Multiprocessing.get_context("fork").Process(target=lambda: 1 / 0, name="bad")
"""
    with pytest.raises(SystemExit) as exc_info:
        _child(cast("Process", _namespace(source)["bad"]))
    assert exc_info.value.code == 1
    err = capsys.readouterr().err
    assert err.startswith("Process bad:\nTraceback (most recent call last):\n")
    assert err.endswith("ZeroDivisionError: division by zero\n")


def test_a_child_s_exit_passes_through() -> None:
    source = (
        "p = Multiprocessing.Process("
        "target=lambda: Argparse.ArgumentParser().parse_args(['--help']))"
    )
    with pytest.raises(SystemExit):
        _child(cast("Process", _namespace(source)["p"]))


@pytest.mark.parametrize("method", ["spawn", "forkserver"])
def test_a_block_cannot_be_pickled_for_a_spawned_child(method: str) -> None:
    source = (
        f'Multiprocessing.get_context("{method}").Process(target=lambda: 1).start()'
    )
    assert (
        f"PicklingError: a '{method}' process is sent its target pickled, and a "
        "block does not pickle — a block runs in a 'fork' process, from "
        "Multiprocessing.get_context('fork')"
    ) in _refusal(source)


def test_the_default_start_method_is_read_when_the_process_starts() -> None:
    source = """
p = Multiprocessing.Process(target=lambda: 1)
Multiprocessing.set_start_method("spawn", force=True)
p.start()
"""
    assert "PicklingError: a 'spawn' process" in _refusal(source)


def test_a_program_that_chooses_no_method_runs_its_block_in_a_fork(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Python's default, "forkserver" on Linux and "spawn" on macOS, sends the
    # target pickled, which a block is not: "fork" is POOP's default (ADR 234).
    multiprocessing.set_start_method(None, force=True)
    source = """
p = Multiprocessing.Process(target=lambda: q.put([1, "two"]))
Multiprocessing.get_start_method(allow_none=True).print()
q = Multiprocessing.Queue()
p.start()
q.get(timeout=10).print()
p.join()
[p.exitcode, Multiprocessing.get_start_method(), Multiprocessing.get_context()].print()
"""
    assert _printed(source, capsys) == "None\n1 two\n0 fork <ForkContext>\n"


@pytest.mark.parametrize(
    "first",
    [
        "Multiprocessing.Process(target=lambda: 1).start()",
        "Multiprocessing.get_start_method()",
        "Multiprocessing.get_context()",
        "Multiprocessing.Lock()",
    ],
)
def test_the_first_use_fixes_fork_where_none_was_chosen(first: str) -> None:
    multiprocessing.set_start_method(None, force=True)
    Interpreter().run_source(first)
    assert multiprocessing.get_start_method(allow_none=True) == "fork"


def test_a_method_the_program_chose_is_kept() -> None:
    multiprocessing.set_start_method(None, force=True)
    source = """
Multiprocessing.set_start_method("spawn")
Multiprocessing.Process(target=lambda: 1).start()
"""
    assert "PicklingError: a 'spawn' process" in _refusal(source)


def test_start_methods_and_contexts(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Multiprocessing.get_all_start_methods().print()
Multiprocessing.set_start_method("fork", force=True)
Multiprocessing.get_start_method().print()
Multiprocessing.get_context().print()
Multiprocessing.get_context("forkserver").get_start_method().print()
Multiprocessing.get_context("spawn").get_context("fork").print()
Multiprocessing.set_start_method(None, force=True)
Multiprocessing.get_start_method(allow_none=True).print()
(Multiprocessing.cpu_count() > 0).print()
Multiprocessing.current_process().name.print()
Multiprocessing.parent_process().print()
Multiprocessing.active_children().print()
Multiprocessing.freeze_support().print()
Multiprocessing.Process().run().print()
ctx = Multiprocessing.get_context("fork")
[[ctx.cpu_count() > 0, ctx.current_process().name, ctx.parent_process(), ctx.active_children()]].print()
"""
    assert _printed(source, capsys) == (
        "forkserver fork spawn\nfork\n<ForkContext>\nforkserver\n<ForkContext>\n"
        "None\nTrue\nMainProcess\nNone\n\nNone\nNone\n[True, 'MainProcess', None, []]\n"
    )


def test_a_process_s_attributes(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
p = Multiprocessing.get_context("fork").Process(target=lambda: Time.sleep(30))
p.name = "sleeper"
p.daemon = True
p.authkey = b"key"
[[p.name, p.daemon, p.authkey, p.ident, p.exitcode]].print()
p.start()
p.is_alive().print()
Multiprocessing.active_children().len().print()
p.terminate()
p.join()
p.exitcode.print()
q = Multiprocessing.get_context("fork").Process(target=lambda: Time.sleep(30))
q.start()
q.kill()
q.join()
q.exitcode.print()
q.close()
Try(lambda: q.is_alive()).except_(ValueError, lambda e: e.print()).run()
"""
    assert _printed(source, capsys) == (
        "['sleeper', True, b'key', None, None]\nTrue\n1\n-15\n-9\n"
        "ValueError: process object is closed\n"
    )


def test_a_process_reads_as_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
p = Multiprocessing.Process(name="p1")
[[p]].print()
"""
    out = _printed(source, capsys)
    assert out.startswith("[<Process name='p1' parent=")
    assert out.endswith(" initial>]\n")


def test_queues(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
q = Multiprocessing.Queue(1)
q.put_nowait({1, 2})
[[q.full(), q.qsize()]].print()
Try(lambda: q.put("x", False)).except_(Queue.Full, lambda e: e.kind().print()).run()
q.get(timeout=5).print()
Try(lambda: q.get(True, 0.01)).except_(Queue.Empty, lambda e: e.kind().print()).run()
Try(lambda: q.get_nowait()).except_(Queue.Empty, lambda e: e.kind().print()).run()
q.close()
q.join_thread()
Try(lambda: q.get()).except_(ValueError, lambda e: e.print()).run()
j = Multiprocessing.JoinableQueue()
j.put("a")
j.put_nowait("b")
[[j.qsize(), j.full()]].print()
[[j.get(), j.get(timeout=5)]].print()
j.empty().print()
Try(lambda: j.get_nowait()).except_(Queue.Empty, lambda e: e.kind().print()).run()
j.task_done()
j.task_done()
j.join()
Try(lambda: j.task_done()).except_(ValueError, lambda e: e.print()).run()
j.cancel_join_thread()
j.close()
j.join_thread()
s = Multiprocessing.SimpleQueue()
s.empty().print()
s.put((1, "two"))
[s.get()].print()
s.close()
c = Multiprocessing.get_context("fork")
[[c.Queue().empty(), c.JoinableQueue(2).full(), c.SimpleQueue().empty()]].print()
"""
    assert _printed(source, capsys) == (
        "[True, 1]\nFull\n{1, 2}\nEmpty\nEmpty\n"
        "ValueError: Queue is closed\n"
        "[2, False]\n['a', 'b']\nTrue\nEmpty\n"
        "ValueError: #task_done was sent more times than items were put\n"
        "True\n(1, 'two')\n[True, False, True]\n"
    )


def test_pipes(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
a, b = Multiprocessing.Pipe()
[[a.readable, a.writable, a.closed]].print()
a.send(["x", 1])
b.poll().print()
[b.recv()].print()
b.send_bytes(b"hello", 1, 3)
a.recv_bytes().print()
b.send_bytes(b"hi")
a.recv_bytes(10).print()
r, w = Multiprocessing.get_context("fork").Pipe(False)
[[r.readable, r.writable, w.readable, w.writable]].print()
With(lambda: w).do(lambda end: end.send(3))
w.closed.print()
r.recv().print()
r.close()
Try(lambda: r.recv()).except_(OSError, lambda e: e.print()).run()
"""
    assert _printed(source, capsys) == (
        "[True, True, False]\nTrue\n['x', 1]\nb'ell'\nb'hi'\n"
        "[True, False, False, True]\nTrue\n3\nOSError: handle is closed\n"
    )


def test_locks_shared_by_processes(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
lock = Multiprocessing.Lock()
With(lambda: lock).do(lambda held: [[held, lock.locked()]].print())
lock.locked().print()
lock.acquire(False).print()
lock.acquire(False).print()
lock.release()
r = Multiprocessing.RLock()
[[r.acquire(), r.acquire(timeout=0.01), r.locked()]].print()
r.release()
r.release()
s = Multiprocessing.Semaphore(2)
s.acquire()
s.get_value().print()
s.release()
b = Multiprocessing.BoundedSemaphore()
Try(lambda: b.release()).except_(ValueError, lambda e: e.print()).run()
c = Multiprocessing.Condition(Multiprocessing.RLock())
With(lambda: c).do(lambda _: [[c.wait(0.01), c.wait_for(lambda: 5, 0.01), c.notify(), c.notify_all()]].print())
Try(lambda: c.notify()).except_(AssertionError, lambda e: e.print()).run()
e = Multiprocessing.Event()
[[e.is_set(), e.wait(0.01)]].print()
e.set()
[[e.is_set(), e.wait()]].print()
e.clear()
e.is_set().print()
bar = Multiprocessing.Barrier(1, action=lambda: "all here".print(), timeout=1)
bar.wait().print()
[[bar.parties, bar.n_waiting, bar.broken]].print()
bar.abort()
Try(lambda: bar.wait()).except_(Threading.BrokenBarrierError, lambda e: e.kind().print()).run()
bar.reset()
bar.broken.print()
ctx = Multiprocessing.get_context("fork")
[ctx.Lock(), ctx.RLock(), ctx.Semaphore(3).get_value(), ctx.BoundedSemaphore(2).get_value()].len().print()
[ctx.Condition().notify_all, ctx.Event().is_set(), ctx.Barrier(2).parties].len().print()
"""
    out = _printed(source, capsys)
    assert out == (
        "[True, True]\nFalse\nTrue\nFalse\n[True, True, True]\n1\n"
        "ValueError: semaphore or lock released too many times\n"
        "[False, 5, None, None]\n"
        "AssertionError: lock is not owned\n"
        "[False, False]\n[True, True]\nFalse\n"
        "all here\n0\n[1, 0, False]\nBrokenBarrierError\nFalse\n4\n3\n"
    )


def test_a_lock_reads_as_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("[[Multiprocessing.Lock()]].print()", capsys) == (
        "[<Lock(owner=None)>]\n"
    )


def test_the_module_s_exceptions(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Try(lambda: Multiprocessing.BufferTooShort("x").raise_()).except_(Multiprocessing.ProcessError, lambda e: e.kind().print()).run()
Try(lambda: Multiprocessing.TimeoutError().raise_()).except_(Multiprocessing.ProcessError, lambda e: e.kind().print()).run()
Try(lambda: Multiprocessing.AuthenticationError().raise_()).except_(Exception, lambda e: e.kind().print()).run()
ctx = Multiprocessing.get_context("fork")
ctx.ProcessError.name().print()
"""
    assert _printed(source, capsys) == (
        "BufferTooShort\nTimeoutError\nAuthenticationError\nProcessError\n"
    )


@pytest.mark.parametrize(
    ("native", "mirror"),
    [
        (multiprocessing.BufferTooShort("x"), BufferTooShort),
        (multiprocessing.TimeoutError("x"), ProcessTimeoutError),
        (multiprocessing.ProcessError("x"), ProcessError),
    ],
)
def test_the_module_s_failures_are_raised_as_their_mirrors(
    native: Exception, mirror: type[BaseException]
) -> None:
    def fail() -> None:
        raise native

    with pytest.raises(mirror):
        _answer(fail)


@pytest.mark.parametrize(
    ("native", "mirror"),
    [(Empty, Empty), (Full, Full)],
)
def test_queue_mirrors_are_the_queue_module_s(native: type, mirror: type) -> None:
    assert native is mirror


@pytest.mark.parametrize(
    ("source", "message"),
    [
        (
            'Multiprocessing.get_context("x")',
            "ValueError: cannot find context for 'x'",
        ),
        (
            "Multiprocessing.Pipe().at(0).recv_bytes_into(b'abc')",
            "TypeError: #recv_bytes_into writes to a bytearray or to a memoryview of one, got a bytes",
        ),
        ("Multiprocessing.Process().sentinel", "ValueError: process not started"),
        (
            "Multiprocessing.get_context(5)",
            "TypeError: #get_context's method must be a str, got an int",
        ),
        (
            "Multiprocessing.set_start_method('fork', force=True)\n"
            "Multiprocessing.set_start_method('spawn')",
            "RuntimeError: context has already been set",
        ),
        (
            "Multiprocessing.get_context('fork').class_()()",
            "TypeError: ForkContext has no constructor — Multiprocessing.get_context answers one",
        ),
        (
            "Multiprocessing.Process(group=1)",
            "AssertionError: #Process's group must be none, got an int",
        ),
        (
            "Multiprocessing.Process(target=5)",
            "TypeError: #Process expects a block, got an int",
        ),
        (
            "Multiprocessing.Process().join()",
            "AssertionError: can only join a started process",
        ),
        (
            "Multiprocessing.Process(daemon='yes')",
            "TypeError: #Process's daemon must be a bool, got a str",
        ),
        (
            "Multiprocessing.Process().daemon = 'yes'",
            "TypeError: #daemon's value must be a bool, got a str",
        ),
        ("Multiprocessing.Process().authkey = 3", "TypeError"),
        (
            "Multiprocessing.Queue('x')",
            "TypeError: #Queue's maxsize must be an int, got a str",
        ),
        (
            "Multiprocessing.Queue().put(1, 'yes')",
            "TypeError: #put's block must be a bool, got a str",
        ),
        (
            "Multiprocessing.Queue().get(True, 'x')",
            "TypeError: #get expects a real number, got a str",
        ),
        (
            "Multiprocessing.Lock().acquire('yes')",
            "TypeError: #acquire's block must be a bool, got a str",
        ),
        (
            "Multiprocessing.Pipe('yes')",
            "TypeError: #Pipe's duplex must be a bool, got a str",
        ),
        (
            "Multiprocessing.Condition(3)",
            "TypeError: #Condition's lock must be a Lock, an RLock or none, got an int",
        ),
        (
            "Multiprocessing.Queue().class_()(ctx=3)",
            "TypeError: #ctx must be a context, got an int",
        ),
        (
            "Multiprocessing.Barrier(1, 3)",
            "TypeError: #Barrier expects a block, got an int",
        ),
        ("Multiprocessing.Semaphore(-1)", "OSError: Invalid argument"),
        (
            "Multiprocessing.get_start_method('yes')",
            "TypeError: #get_start_method's allow_none must be a bool, got a str",
        ),
    ],
)
def test_refusals_are_poop_s(source: str, message: str) -> None:
    assert message in _refusal(source)


def test_a_connection_has_no_constructor() -> None:
    source = "a, b = Multiprocessing.Pipe()\na.class_()()"
    assert (
        "TypeError: Connection has no constructor — Multiprocessing.Pipe answers two"
    ) in _refusal(source)


def test_an_uninitialized_subclass_is_refused() -> None:
    source = """
class Lazy(Multiprocessing.Process):
    def __init__(self):
        pass

Lazy().start()
"""
    assert (
        "RuntimeError: #start was sent to a Lazy whose initializer never ran — "
        "a subclass's initializer must send the one it inherits"
    ) in _refusal(source)


def test_importing_multiprocessing_names_multiprocessing() -> None:
    with pytest.raises(
        ValidationError, match="multiprocessing is already in scope as Multiprocessing"
    ):
        Interpreter().run_source("import multiprocessing")


def test_mirrors_are_mirrors() -> None:
    assert issubclass(ProcessError, mirrors.Exception)


def test_interrupt_stops_a_process_as_ctrl_c_does(
    capfd: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source("""
class Waiting:
    def run(self, ready):
        ready.set()
        Time.sleep(30)

fork = Multiprocessing.get_context("fork")
ready = fork.Event()
p = fork.Process(target=lambda: Waiting().run(ready))
p.start()
ready.wait()
p.interrupt()
p.join()
(p.exitcode == 0).print()
""")
    assert capfd.readouterr().out == "False\n"


def test_a_process_is_named_after_its_class(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source("""
class Worker(Multiprocessing.Process):
    limit = 1


Worker().name.slice(0, 7).print()
Worker(name="mine").name.print()
Multiprocessing.Process().name.slice(0, 8).print()
""")
    assert capsys.readouterr().out == "Worker-\nmine\nProcess-\n"
