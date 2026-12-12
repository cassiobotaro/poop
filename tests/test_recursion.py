"""Recursion is POOP's substitute for a loop, so its ceiling is POOP's problem.

POOP mirrors `RecursionError` because recursion is POOP's substitute for every
loop, which makes it the most reachable failure (ADR 34,
`doc/adr/0034-only-the-exceptions-poop-can-reach-are-mirrored.md`). The class was
mirrored, the failure was catchable, and the budget it ran against had never
been looked at: one POOP message send is six Python frames, so a self-sending
message ran 164 levels deep where the same recursion written as a Python
function runs 998 — both under CPython's default limit of 1000.

Only two of those six frames are the program's. The other four are POOP getting
out of its own way, and two of them are `_MethodBlock.__call__` — the
"a method read off an object is a block" feature, which cost a third of the
ceiling with the price unrecorded until now.
"""

import sys

import pytest

from poop.errors import ExecutionError
from poop.executor import _RECURSION_LIMIT
from poop.interpreter import Interpreter

_COUNTER = """class Countdown(Object):
    def count(self, n):
        return (n <= 0).if_true_if_false(lambda: 0, lambda: self.count(n - 1) + 1)


Countdown().count({depth}).print()
"""


def _runs(depth: int) -> bool:
    try:
        Interpreter().run_source(_COUNTER.format(depth=depth))
    except ExecutionError:
        return False
    return True


def test_a_poop_recursion_reaches_the_depth_a_python_one_does() -> None:
    # The target the limit is sized for: a POOP program gets roughly the
    # thousand levels a Python program already gets. A language should not be
    # an order of magnitude shallower than the one it is built on, least of all
    # the one that banned `for`.
    assert _runs(900)


def test_the_old_ceiling_is_well_clear() -> None:
    # 164 was the measured depth before the limit was sized from the frame
    # cost. Anything at or below it must now be unremarkable.
    assert _runs(164)
    assert _runs(300)


def test_running_out_is_still_a_catchable_error() -> None:
    # The floor under the raised ceiling: CPython 3.15 guards the C stack
    # separately and answers a `RecursionError` rather than crashing, which is
    # what makes raising the limit safe rather than a gamble.
    with pytest.raises(ExecutionError, match="RecursionError"):
        Interpreter().run_source(_COUNTER.format(depth=100_000))


def test_a_program_can_catch_it_by_name() -> None:
    Interpreter().run_source(
        "class Countdown(Object):\n"
        "    def count(self, n):\n"
        "        return self.count(n + 1)\n"
        "\n"
        "Try(lambda: Countdown().count(0)).except_(\n"
        '    RecursionError, lambda e: "caught".print()\n'
        ").run()\n"
    )


def test_the_refusal_names_the_substitutes_by_shape() -> None:
    # CPython's `maximum recursion depth exceeded` names no receiver, offers no
    # substitute, and states a limit measured in Python frames — six of which
    # go to one POOP message send.
    with pytest.raises(ExecutionError) as info:
        Interpreter().run_source(_COUNTER.format(depth=100_000))
    message = str(info.value)
    assert "while_true" in message
    assert "col.do(" in message
    assert "maximum recursion depth exceeded" not in message
    assert "Stack overflow" not in message


def test_the_loop_substitutes_have_no_ceiling_at_all() -> None:
    # `while_true` and `while_false` are real Python `while` loops, which is why
    # this item is about *structural* recursion and `collatz.py` is safe at any
    # input. Ten thousand iterations would be far past any recursion limit.
    Interpreter().run_source(
        "class C(Object):\n"
        "    def init(self):\n"
        "        self._n = 0\n"
        "        return self\n"
        "    def run(self):\n"
        "        (lambda: self._n < 10000).while_true(lambda: self.step())\n"
        "        return self._n\n"
        "    def step(self):\n"
        "        self._n = self._n + 1\n"
        "\n"
        "C().init().run().print()\n"
    )


def test_execute_puts_the_recursion_limit_back() -> None:
    # The budget is raised for the duration of one program and no longer: a
    # library function that left the process-wide limit raised was a side
    # effect every later test — and pytest itself — ran under.
    before = sys.getrecursionlimit()
    Interpreter().run_source("x = 1\n")
    assert sys.getrecursionlimit() == before


def test_execute_keeps_a_limit_a_caller_raised_higher() -> None:
    before = sys.getrecursionlimit()
    sys.setrecursionlimit(_RECURSION_LIMIT + 1)
    try:
        Interpreter().run_source("x = 1\n")
        assert sys.getrecursionlimit() == _RECURSION_LIMIT + 1
    finally:
        sys.setrecursionlimit(before)


_ASYNC_COUNTER = """class Countdown(Object):
    async def zero(self):
        return 0

    async def count(self, n):
        return (n <= 0).if_true_if_false(
            lambda: self.zero(), lambda: self.count(n - 1)
        ).await_() + 1


Async.run(Countdown().count({depth})).print()
"""


def test_an_awaited_recursion_reaches_the_depth_a_sent_one_does() -> None:
    # An awaited send is not deeper in frames than a synchronous one: measured
    # on 3.15.2 under this limit, the async counter ran 5980 levels where the
    # synchronous one ran 998, so the sizing above needs no factor for it.
    Interpreter().run_source(_ASYNC_COUNTER.format(depth=900))


_THREADED = """class Countdown(Object):
    def count(self, n):
        return (n <= 0).if_true_if_false(lambda: 0, lambda: self.count(n - 1) + 1)


Threading.Thread(target=lambda: [Time.sleep(0.1), Countdown().count(500).print()]).start()
{end}
"""


@pytest.mark.parametrize("end", ["ValueError.raise_('boom')", "exit(4)"])
def test_a_thread_keeps_the_budget_when_the_main_thread_ends_early(
    end: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # Python waits for a thread that is not a daemon however the main thread
    # ends; it runs under the program's limit until it ends.
    with pytest.raises((ExecutionError, SystemExit)):
        Interpreter().run_source(_THREADED.format(end=end))
    assert capsys.readouterr().out == "500\n"
