"""`Multiprocessing.Manager`: values a forked server holds, reached through proxies (ADR 250)."""

import multiprocessing
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types.multiprocessing_manager import Cell, _Held, _unpacked
from poop.types.none import none
from poop.types.pickle_ import dumped
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Iterator


@pytest.fixture(autouse=True)
def _start_method() -> Iterator[None]:
    """Each test leaves the start method as it found it."""
    saved = multiprocessing.get_start_method(allow_none=True)
    yield
    multiprocessing.set_start_method(saved, force=True)


@pytest.fixture(autouse=True)
def _servers_stopped() -> Iterator[None]:
    """A server a program left running ends with its test, as with its program."""
    yield
    for child in multiprocessing.active_children():
        if child.name.startswith("SyncManager-"):
            child.terminate()
            child.join()


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


_WORKERS = """
m = Multiprocessing.Manager()
l = m.list([10])
d = m.dict()
v = m.Value("i", 0)
lock = m.Lock()
q = m.Queue()
class W:
    def work(self, n):
        l.append(n)
        d.at_put(n, n * n)
        With(lambda: lock).do(lambda _: v.set(v.get() + n))
        q.put(n)
ps = list(range(4).map(lambda n: Multiprocessing.Process(target=W().work, args=(n,))))
ps.do(lambda p: p.start())
ps.do(lambda p: p.join())
"""


def test_children_change_the_values_the_server_holds(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        _WORKERS
        + "l.sorted().print()\nl.len().print()\n"
        + "d.keys().sorted().print()\nd.at(3).print()\n"
        + "v.value.print()\nv.print()\nq.qsize().print()\n"
        + "l.class_().name().print()\nd.class_().name().print()\n"
        + "v.class_().name().print()\nlock.class_().name().print()\n"
        + "q.class_().name().print()\nm.shutdown()\n",
        capsys,
    )
    assert printed == (
        "0 1 2 3 10\n5\n0 1 2 3\n9\n6\nValue('i', 6)\n4\n"
        "ListProxy\nDictProxy\nValueProxy\nAcquirerProxy\nAutoProxy\n"
    )


def test_a_message_with_a_block_runs_on_a_copy(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "m = Multiprocessing.Manager()\n"
        "l = m.list([3, 1, 2])\n"
        'l.do(lambda x: x.print(end=" "))\n"".print()\n'
        "list(l.filter(lambda x: x > 1)).print()\n"
        "list(l).print()\n"
        "Try(lambda: l.sort(key=lambda x: x.negated())).except_(\n"
        "    Pickle.PicklingError, lambda e: e.message().print()).run()\n"
        "Try(lambda: l.append(lambda: 1)).except_(\n"
        "    Pickle.PicklingError, lambda e: e.message().print()).run()\n"
        "l.print()\n"
        "l.sort()\nl.print()\n",
        capsys,
    )
    assert printed == (
        "3 1 2 \n3 2\n3 1 2\n"
        "#sort changes a value its manager holds, and its block does not pickle to run there\n"
        "#append changes a value its manager holds, and its block does not pickle to run there\n"
        "3 1 2\n1 2 3\n"
    )


def test_a_namespace_is_read_and_written_by_attribute(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "m = Multiprocessing.Manager()\n"
        "ns = m.Namespace(a=1)\n"
        'ns.b = "x"\n'
        "ns.print()\nns.a.print()\n"
        "class W:\n"
        "    def work(self):\n"
        "        ns.a = ns.a + 41\n"
        "p = Multiprocessing.Process(target=W().work)\np.start()\np.join()\n"
        "ns.a.print()\n"
        "Try(lambda: ns.zz).except_(AttributeError, lambda e: e.message().print()).run()\n"
        "m.shutdown()\n",
        capsys,
    )
    assert printed == (
        "Namespace(a=1, b='x')\n1\n42\n'Namespace' object has no attribute 'zz'\n"
    )


def test_a_namespace_field_is_deleted_as_an_attribute() -> None:
    from poop.types import mirrors  # noqa: PLC0415 — only here
    from poop.types.int import Int  # noqa: PLC0415 — only here
    from poop.types.multiprocessing_manager import manager  # noqa: PLC0415 — only here

    made = manager()
    ns = made.Namespace(a=Int(1), b=Int(2))
    delattr(ns, "b")
    assert str(ns) == "Namespace(a=1)"
    with pytest.raises(AttributeError, match="does not understand #_hidden"):
        getattr(ns, "_hidden")  # noqa: B009 — an attribute a program cannot spell
    with pytest.raises(mirrors.AttributeError, match="no attribute 'b'"):
        delattr(ns, "b")
    made.shutdown()


def test_locks_conditions_events_barriers_and_queues_work_across_processes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "m = Multiprocessing.Manager()\n"
        "c = m.Condition(m.Lock())\n"
        "e = m.Event()\n"
        "b = m.Barrier(2)\n"
        "q = m.JoinableQueue()\n"
        "box = m.list()\n"
        "class W:\n"
        "    def waiter(self):\n"
        "        With(lambda: c).do(\n"
        "            lambda _: c.wait_for(lambda: box.len() > 0, timeout=20))\n"
        "        e.set()\n"
        "        b.wait(timeout=20)\n"
        "        box.append(q.get() * 10)\n"
        "        q.task_done()\n"
        "p = Multiprocessing.Process(target=W().waiter)\n"
        "p.start()\n"
        "With(lambda: c).do(lambda _: [box.append(1), c.notify_all()])\n"
        "e.wait(timeout=20).print()\n"
        "b.wait(timeout=20).class_().name().print()\n"
        "q.put(4)\nq.join()\np.join()\n"
        "box.print()\n"
        "c.class_().name().print()\ne.class_().name().print()\n"
        "b.class_().name().print()\n"
        "Try(lambda: m.Queue().get(timeout=0.05)).except_(\n"
        "    Queue.Empty, lambda e: e.class_().name().print()).run()\n",
        capsys,
    )
    assert printed == (
        "True\nint\n1 40\nConditionProxy\nEventProxy\nBarrierProxy\nEmpty\n"
    )


def test_wait_for_answers_false_when_its_timeout_passes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "m = Multiprocessing.Manager()\n"
        "c = m.Condition()\n"
        "c.acquire()\n"
        "c.wait_for(lambda: False, timeout=0.1).print()\n"
        "c.wait_for(lambda: 5).print()\n"
        "c.release()\n",
        capsys,
    )
    assert printed == "False\n5\n"


def test_rlocks_semaphores_and_arrays(capsys: pytest.CaptureFixture[str]) -> None:
    printed = _printed(
        "m = Multiprocessing.Manager()\n"
        "r = m.RLock()\n"
        "r.acquire().print()\nr.acquire().print()\nr.release()\nr.release()\n"
        "s = m.Semaphore(2)\ns.acquire().print()\ns.acquire().print()\n"
        "s.acquire(timeout=0.01).print()\n"
        "bs = m.BoundedSemaphore()\nbs.acquire()\nbs.release()\n"
        "Try(lambda: bs.release()).except_(ValueError, lambda e: e.message().print()).run()\n"
        "m.Semaphore().class_().name().print()\n"
        'a = m.Array("i", [1, 2, 3])\n'
        "a.at(1).print()\na.at_put(1, 7).class_().name().print()\na.print()\n"
        "a.len().print()\n"
        "m.Queue(1).put(1).print()\n",
        capsys,
    )
    assert printed == (
        "True\nTrue\nTrue\nTrue\nFalse\nSemaphore released too many times\n"
        "AcquirerProxy\n2\nArrayProxy\narray('i', [1, 7, 3])\n3\nNone\n"
    )


def test_a_manager_is_entered_started_and_left_shut_down(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "With(lambda: Multiprocessing.Manager()).do(lambda m: m.dict(a=1).print())\n"
        "m = Multiprocessing.get_context('fork').Manager()\n"
        "m.print()\nm.class_().name().print()\n"
        "m.address.class_().name().print()\n"
        "l = m.list()\nm.shutdown()\nm.join()\nm.shutdown()\n"
        "Try(lambda: l.append(1)).except_(OSError, lambda e: e.class_().name().print()).run()\n",
        capsys,
    )
    assert printed == (
        "{'a': 1}\n<multiprocessing.managers.SyncManager state=started>\n"
        "SyncManager\nstr\nBrokenPipeError\n"
    )


def test_the_refusals_are_pythons_in_poop_s_words() -> None:
    assert "ListProxy does not understand #frob" in _refusal(
        "Multiprocessing.Manager().list().frob()"
    )
    assert "list has no element at 9" in _refusal(
        "Multiprocessing.Manager().list().at(9)"
    )
    assert "a ListProxy is sent to a manager only to build a value on it" in _refusal(
        "m = Multiprocessing.Manager()\nm.list().append(m.list())"
    )
    assert "a 'spawn' manager's server is sent what it holds pickled" in _refusal(
        "Multiprocessing.get_context('spawn').Manager()"
    )
    assert "ListProxy has no constructor" in _refusal(
        "Multiprocessing.Manager().list().class_()()"
    )


def test_an_unstarted_manager_builds_nothing() -> None:
    from poop.types import mirrors  # noqa: PLC0415 — only here
    from poop.types.multiprocessing_manager import SyncManager  # noqa: PLC0415 — only here

    made = SyncManager()
    assert str(made) == "<multiprocessing.managers.SyncManager state=initial>"
    made.shutdown()
    made.join()
    with pytest.raises(mirrors.ValueError, match="the manager is not started"):
        made.list()


def test_the_server_side_carries_errors_and_answers_none_for_itself() -> None:
    from poop.types.list import List  # noqa: PLC0415 — only here

    held = _Held(List)
    assert held.send("__build__", (), {}) == (True, dumped(none))
    assert held.send("sort", (), {})[0]
    ok, data = held.send("frob", (), {})
    assert not ok
    assert data
    assert held.send("__str__", (), {}) == (True, dumped(Str("[]")))
    assert str(Cell("i", 1)) == "Value('i', 1)"
    assert _unpacked(("v", dumped(List()))) is not None


def test_a_value_is_set_by_message_and_by_attribute(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        "m = Multiprocessing.Manager()\n"
        'v = m.Value("d", 1.5)\n'
        "v.set(2.5)\nv.value.print()\n"
        "v.value = 4\nv.get().print()\nv.print()\n"
        "c = m.Condition()\nbox = m.list()\n"
        "class W:\n"
        "    def fill(self):\n"
        "        Time.sleep(0.1)\n"
        "        With(lambda: c).do(lambda _: [box.append(1), c.notify_all()])\n"
        "t = Threading.Thread(target=W().fill)\nt.start()\n"
        "With(lambda: c).do(lambda _: c.wait_for(lambda: box.len() > 0).print())\n"
        "t.join()\n",
        capsys,
    )
    assert printed == "2.5\n4\nValue('d', 4)\nTrue\n"


def test_what_the_server_builds_and_answers() -> None:
    from poop.types import mirrors  # noqa: PLC0415 — only here
    from poop.types.block import Block  # noqa: PLC0415 — only here
    from poop.types.dict import Dict  # noqa: PLC0415 — only here
    from poop.types.int import Int  # noqa: PLC0415 — only here
    from poop.types.list import List  # noqa: PLC0415 — only here
    from poop.types.multiprocessing_manager import (  # noqa: PLC0415 — only here
        _builders,
        _written,
    )
    from poop.types.pickle_ import PicklingError, loaded  # noqa: PLC0415 — only here

    built = _builders()
    assert str(built["Value"](Str("i"), Int(3))) == "Value('i', 3)"
    assert str(built["Array"](Str("i"), List(Int(1)))) == "array('i', [1])"
    assert str(built["Namespace"](a=Int(1))) == "{'a': 1}"
    assert str(built["list"]()) == "[]"
    cell = Cell(Str("i"), Int(1))
    cell.set(Int(2))
    assert cell.get() == Int(2)
    mapping = Dict()
    mapping._data[Str("k")] = Int(1)
    assert str(loaded(_written(mapping.keys()))) == "['k']"
    with pytest.raises(PicklingError, match="a manager answers what Pickle writes"):
        _written(Block(lambda: 1))
    with pytest.raises(mirrors.EOFError):
        _across_raising(EOFError("gone"))
    from poop.types.multiprocessing_ import ProcessError  # noqa: PLC0415 — only here

    with pytest.raises(ProcessError):
        _across_raising(multiprocessing.ProcessError("stopped"))


def _across_raising(exc: BaseException) -> None:
    from poop.types.multiprocessing_manager import _across  # noqa: PLC0415 — only here

    def fail() -> None:
        raise exc

    _across(fail)


def test_another_proxy_s_value_is_found_on_the_server(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from types import SimpleNamespace  # noqa: PLC0415 — only here

    from poop.types.list import List  # noqa: PLC0415 — only here

    held = _Held(List)
    held.send("__build__", (), {})
    server = SimpleNamespace(id_to_obj={"7f": (held, None, None)})
    monkeypatch.setattr(
        multiprocessing.process.current_process(),
        "_manager_server",
        server,
        raising=False,
    )
    assert _unpacked(("p", "7f")) is held.obj


def test_an_unstarted_manager_is_started_when_entered() -> None:
    from poop.types.multiprocessing_manager import SyncManager  # noqa: PLC0415 — only here

    made = SyncManager()
    with made as entered:
        assert entered is made
        assert str(made) == "<multiprocessing.managers.SyncManager state=started>"
        assert str(made.list()) == "[]"


def test_what_stands_for_no_value_is_not_copied(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
m = Multiprocessing.Manager()
[m.Lock(), m.Namespace()].do(lambda held: Try(lambda: Copy.deepcopy(held)).except_(
    Pickle.PicklingError, lambda e: e.message().print()
).run())
m.shutdown()
"""
    assert _printed(source, capsys) == (
        "cannot copy what an AcquirerProxy stands for\n"
        "cannot copy what a NamespaceProxy stands for\n"
    )


def test_a_program_s_class_cannot_sort_a_managed_list(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
m = Multiprocessing.Manager()
shared = m.list([2, 1])
Try(lambda: shared.sort(key=lambda x: x)).except_(
    Pickle.PicklingError, lambda e: e.message().print()
).run()
shared.print()
m.shutdown()
"""
    assert _printed(source, capsys) == (
        "#sort changes a value its manager holds, and its block does not pickle to "
        "run there\n2 1\n"
    )
