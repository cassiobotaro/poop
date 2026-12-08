import sched

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.sched_ import Event, Sched, Scheduler

# A clock the program advances itself, so no test waits on the real one.
_VIRTUAL = (
    "clock = [0]\n"
    "log = []\n"
    "s = Sched.scheduler(lambda: clock.at(0), "
    "lambda d: clock.at_put(0, clock.at(0) + d))\n"
)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_sched_mirrors_every_name_of_the_sched_module() -> None:
    # A later Python's new name fails here rather than going unmirrored.
    mirrored = {name for name in vars(Sched) if is_message(name)}
    assert mirrored == {*sched.__all__, "Event"}


def test_the_scheduler_answers_every_method_of_python_s() -> None:
    native = {n for n in vars(sched.scheduler) if not n.startswith("_")}
    assert {n for n in vars(Scheduler) if is_message(n)} == native | {
        "timefunc",
        "delayfunc",
    }


def test_an_event_answers_every_field_of_python_s() -> None:
    assert {n for n in vars(Event) if is_message(n)} == set(sched.Event._fields)


def test_sched_is_named_sched(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Sched.name().print()", capsys) == "Sched\n"


def test_sched_has_no_instances() -> None:
    assert (
        "TypeError: Sched has no instances — send its names to the class, "
        "as in Sched.scheduler()"
    ) in _refusal("Sched()")


def test_sched_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Sched = 1")


def test_events_run_in_time_then_priority_order(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _VIRTUAL + (
        's.enterabs(5, 2, lambda: log.append("five-low"))\n'
        's.enterabs(5, 1, lambda: log.append("five-high"))\n'
        's.enterabs(1, 1, lambda: log.append("one"))\n'
        "s.run()\n"
        "log.repr().print()\n"
        "clock.at(0).print()\n"
        "s.empty().print()"
    )
    assert _printed(source, capsys) == "['one', 'five-high', 'five-low']\n5\nTrue\n"


def test_enter_counts_from_the_clock(capsys: pytest.CaptureFixture[str]) -> None:
    source = _VIRTUAL + ("clock.at_put(0, 10)\ns.enter(3, 1, lambda: 0).time.print()")
    assert _printed(source, capsys) == "13\n"


def test_an_action_gets_its_arguments_and_keywords(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _VIRTUAL + (
        "s.enter(1, 1, lambda a, b, sep: log.append(a + sep + b), "
        '("x", "y"), {"sep": "-"})\n'
        's.enter(2, 1, lambda word: log.append(word), ["z"])\n'
        "s.run()\n"
        "log.repr().print()"
    )
    assert _printed(source, capsys) == "['x-y', 'z']\n"


def test_cancel_takes_an_event_out(capsys: pytest.CaptureFixture[str]) -> None:
    source = _VIRTUAL + (
        's.enter(1, 1, lambda: log.append("kept"))\n'
        'dropped = s.enter(2, 1, lambda: log.append("dropped"))\n'
        "s.cancel(dropped)\n"
        "s.queue.len().print()\n"
        "s.run()\n"
        "log.repr().print()"
    )
    assert _printed(source, capsys) == "1\n['kept']\n"


def test_run_without_blocking_answers_the_wait(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _VIRTUAL + (
        's.enterabs(0, 1, lambda: log.append("now"))\n'
        's.enterabs(4, 1, lambda: log.append("later"))\n'
        "s.run(False).print()\n"
        "log.repr().print()\n"
        "s.run(blocking=False).print()\n"
        "clock.at_put(0, 4)\n"
        "s.run(False).print()\n"
        "log.repr().print()"
    )
    assert _printed(source, capsys) == "4\n['now']\n4\nNone\n['now', 'later']\n"


def test_the_queue_lists_events_in_order(capsys: pytest.CaptureFixture[str]) -> None:
    source = _VIRTUAL + (
        "s.enterabs(2, 1, lambda: 0)\n"
        "s.enterabs(1, 1, lambda: 0)\n"
        "list(s.queue.map(lambda e: e.time)).repr().print()\n"
        "s.queue.class_name().print()"
    )
    assert _printed(source, capsys) == "[1, 2]\nlist\n"


def test_an_event_is_a_tuple_of_six_fields(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _VIRTUAL + (
        'e = s.enterabs(7, 2, lambda w: w, ("a",), {"k": 1})\n'
        "e.class_name().print()\n"
        "e.len().print()\n"
        "e.time.print()\n"
        "e.priority.print()\n"
        "e.sequence.print()\n"
        'e.action("b").print()\n'
        "e.argument.repr().print()\n"
        "e.kwargs.repr().print()\n"
        "e.repr().print()"
    )
    assert _printed(source, capsys) == (
        "Event\n6\n7\n2\n0\nb\n('a',)\n{'k': 1}\n"
        "Sched.Event(time=7, priority=2, sequence=0, action=<block>, "
        "argument=('a',), kwargs={'k': 1})\n"
    )


def test_an_event_can_be_built_and_compared(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "a = Sched.Event(1, 1, 0, lambda: 0, (), {})\n"
        "b = Sched.Event(2, 1, 1, lambda: 0, (), {})\n"
        "(a < b).print()\n"
        "a.time.print()"
    )
    assert _printed(source, capsys) == "True\n1\n"


def test_the_default_clock_is_time_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "s = Sched.scheduler()\n"
        "s.timefunc.class_name().print()\n"
        "s.delayfunc.class_name().print()\n"
        "s.timefunc().class_name().print()\n"
        "log = []\n"
        's.enter(0.001, 1, lambda: log.append("ran"))\n'
        "s.run()\n"
        "log.repr().print()"
    )
    assert _printed(source, capsys) == "block\nblock\nfloat\n['ran']\n"


def test_a_given_clock_is_answered_back(capsys: pytest.CaptureFixture[str]) -> None:
    source = _VIRTUAL + "s.timefunc().print()\ns.delayfunc(2).print()\nclock.print()"
    assert _printed(source, capsys) == "0\n2\n2\n"


def test_an_error_in_an_action_reaches_the_program(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _VIRTUAL + (
        "s.enter(1, 1, lambda: 1 / 0)\n"
        "Try(lambda: s.run()).except_(\n"
        "    ZeroDivisionError, lambda e: e.kind().name().print()\n"
        ").run()\n"
        "s.empty().print()"
    )
    assert _printed(source, capsys) == "ZeroDivisionError\nTrue\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            's.enter("soon", 1, lambda: 0)',
            "TypeError: #enter's delay must be a number, got a str",
        ),
        (
            "s.enter(1, True, lambda: 0)",
            "TypeError: #enter's priority must be a number, got a bool",
        ),
        (
            "s.enterabs(None, 1, lambda: 0)",
            "TypeError: #enterabs's time must be a number, got a NoneType",
        ),
        (
            "s.enter(1, 1, 5)",
            "TypeError: #enter expects a block, got an int — write .enter(lambda: …)",
        ),
        (
            "s.enter(1, 1, lambda: 0, 5)",
            "TypeError: #enter expects a collection, got an int",
        ),
        (
            "s.enter(1, 1, lambda: 0, (), [1])",
            "TypeError: #enter's kwargs must be a dict, got a list",
        ),
        (
            "s.enter(1, 1, lambda: 0, (), {1: 2})",
            "TypeError: #enter's kwargs must name parameters with a str, got an int",
        ),
        (
            "s.cancel(1)",
            "TypeError: #cancel expects an event, got an int",
        ),
        (
            "e = s.enter(1, 1, lambda: 0)\ns.cancel(e)\ns.cancel(e)",
            "ValueError: #cancel's event is not in the queue",
        ),
        (
            'Sched.scheduler(lambda: "now").enter(1, 1, lambda: 0)',
            "TypeError: #scheduler's clock must be a number, got a str",
        ),
        (
            "Sched.scheduler(5)",
            "TypeError: #scheduler expects a clock, got an int — "
            "write .scheduler(lambda: …)",
        ),
        (
            "Sched.scheduler(None, 5)",
            "TypeError: #scheduler expects a delay, got an int — "
            "write .scheduler(lambda seconds: …)",
        ),
    ],
)
def test_a_refusal_is_in_poop_s_words(source: str, refusal: str) -> None:
    assert refusal in _refusal(_VIRTUAL + source)
