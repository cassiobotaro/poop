"""`ExceptionGroup`, `BaseExceptionGroup` and `Try.except_star` (ADR 266)."""

import asyncio

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types.error import Error
from poop.types.exceptions import MIRRORS, describe_uncaught
from poop.types.string import Str
from poop.types.try_ import Try
from poop.types.tuple import Tuple

_GROUP = (
    'g = ExceptionGroup("boom", [ValueError("a"), TypeError("b"), KeyError("k")])\n'
)


def _out(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _failure(source: str) -> ExecutionError:
    """The failure a program let escape; its `message` is the report's last line."""
    with pytest.raises(ExecutionError) as info:
        Interpreter().run_source(source)
    return info.value


def test_a_group_prints_as_python_s_does(capsys: pytest.CaptureFixture[str]) -> None:
    assert _out(_GROUP + "g.print()\ng.message().print()\n", capsys) == (
        "ExceptionGroup: boom (3 sub-exceptions)\nboom (3 sub-exceptions)\n"
    )


def test_a_group_answers_its_members_as_errors(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _out(
        _GROUP + "g.exceptions.print()\ng.exceptions.at(0).kind().print()\n", capsys
    )
    assert out == "a b k\nValueError\n"


def test_split_answers_the_match_and_the_rest(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _GROUP + (
        "parts = g.split(LookupError)\n"
        "parts.at(0).exceptions.print()\n"
        "parts.at(1).exceptions.print()\n"
        "g.split(OSError).print()\n"
        "g.split(Exception).at(1).print()\n"
    )
    assert _out(source, capsys) == ("k\na b\nNone boom (3 sub-exceptions)\nNone\n")


def test_subgroup_takes_a_class_a_tuple_or_a_block(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _GROUP + (
        "g.subgroup((TypeError, KeyError)).exceptions.print()\n"
        'g.subgroup(lambda e: e.message() == "a").exceptions.print()\n'
        "g.subgroup(OSError).print()\n"
    )
    assert _out(source, capsys) == "b k\na\nNone\n"


def test_split_refuses_what_is_no_condition() -> None:
    failure = _failure(_GROUP + "g.split(5)\n")
    assert failure.message.endswith(
        "TypeError: #split takes an exception class, a tuple of them or a block, got an int"
    )


def test_derive_keeps_the_message(capsys: pytest.CaptureFixture[str]) -> None:
    source = _GROUP + 'g.derive([OSError("x")]).print()\n'
    assert _out(source, capsys) == "ExceptionGroup: boom (1 sub-exception)\n"


def test_a_base_group_of_exceptions_is_an_exception_group(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'BaseExceptionGroup("m", [ValueError("x")]).kind().print()\n'
        'BaseExceptionGroup("m", (KeyboardInterrupt("x"),)).kind().print()\n'
        "ExceptionGroup.superclass().print()\n"
        "ExceptionGroup.is_subclass(Exception).print()\n"
    )
    assert _out(source, capsys) == (
        "ExceptionGroup\nBaseExceptionGroup\nBaseExceptionGroup\nTrue\n"
    )


def test_a_group_holds_a_caught_error(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "Try(lambda: 1 / 0).except_(ZeroDivisionError, "
        'lambda e: ExceptionGroup("m", [e]).exceptions.at(0).kind().print()).run()\n'
    )
    assert _out(source, capsys) == "ZeroDivisionError\n"


@pytest.mark.parametrize(
    ("call", "sentence"),
    [
        (
            "ExceptionGroup()",
            "TypeError: ExceptionGroup takes a message and a list of exceptions, got nothing",
        ),
        (
            'ExceptionGroup("m")',
            "TypeError: ExceptionGroup takes a message and a list of exceptions, got 1 argument",
        ),
        (
            'ExceptionGroup(5, [ValueError("x")])',
            "TypeError: #ExceptionGroup's message must be a str, got an int",
        ),
        (
            'ExceptionGroup("m", 5)',
            "TypeError: #ExceptionGroup's exceptions must be a list or a tuple, got an int",
        ),
        (
            'ExceptionGroup("m", [5])',
            "TypeError: #ExceptionGroup holds exceptions, got an int",
        ),
        (
            'ExceptionGroup("m", [])',
            "ValueError: #ExceptionGroup needs at least one exception",
        ),
        (
            'ExceptionGroup("m", [KeyboardInterrupt()])',
            "TypeError: an ExceptionGroup holds only exceptions under Exception, "
            "got a KeyboardInterrupt — build a BaseExceptionGroup for it",
        ),
    ],
)
def test_a_group_refuses_wrong_arguments(call: str, sentence: str) -> None:
    assert _failure(call + "\n").message.endswith(sentence)


def test_except_star_hands_each_clause_its_part(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _GROUP + (
        "Try(lambda: g.raise_()).except_star(ValueError, lambda p: p.print())"
        ".except_star((TypeError, LookupError), lambda p: p.exceptions.print()).run()\n"
    )
    assert _out(source, capsys) == (
        "ExceptionGroup: boom (1 sub-exception)\nTypeError: b KeyError: k\n"
    )


def test_except_star_answers_the_last_handler_s_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _GROUP + (
        "Try(lambda: g.raise_()).except_star(ValueError, lambda p: 1)"
        ".except_star(Exception, lambda p: 2).run().print()\n"
        "Try(lambda: 3).except_star(ValueError, lambda p: 1).run().print()\n"
    )
    assert _out(source, capsys) == "2\n3\n"


def test_except_star_wraps_a_lone_exception(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Try(lambda: ValueError.raise_("lone")).except_star(ValueError, '
        "lambda p: p.exceptions.print()).run()\n"
    )
    assert _out(source, capsys) == "ValueError: lone\n"


def test_except_star_raises_a_lone_unmatched_exception_as_itself() -> None:
    failure = _failure(
        'Try(lambda: TypeError.raise_("t")).except_star(ValueError, lambda p: 0).run()\n'
    )
    assert failure.message.endswith("TypeError: t")


def test_except_star_raises_again_what_no_clause_took() -> None:
    failure = _failure(
        _GROUP + "Try(lambda: g.raise_()).except_star(ValueError, lambda p: 0).run()\n"
    )
    assert failure.message.endswith(
        "ExceptionGroup: boom (2 sub-exceptions)\n  TypeError: b\n  KeyError: k"
    )


def test_except_star_gathers_what_its_handlers_raise() -> None:
    escaped = _failure(
        _GROUP + "Try(lambda: g.raise_()).except_star(ValueError, "
        'lambda p: OSError.raise_("h")).run()\n'
    ).__cause__
    assert isinstance(escaped, BaseExceptionGroup)
    first, rest = escaped.exceptions
    assert isinstance(first, OSError)
    assert isinstance(rest, BaseExceptionGroup)
    assert len(rest.exceptions) == 2


def test_except_star_raises_a_handler_s_failure_in_a_group_when_all_matched() -> None:
    escaped = _failure(
        'Try(lambda: ValueError.raise_("v")).except_star(ValueError, '
        'lambda p: OSError.raise_("h")).run()\n'
    ).__cause__
    assert isinstance(escaped, BaseExceptionGroup)
    assert [type(e) for e in escaped.exceptions] == [MIRRORS["OSError"]]


def test_a_try_cannot_mix_the_two_kinds_of_clause() -> None:
    sentence = (
        "TypeError: a Try cannot mix #except_ and #except_star, "
        "as a try cannot mix except and except*"
    )
    assert _failure(
        "Try(lambda: 1).except_(ValueError, lambda e: 0).except_star(ValueError, lambda p: 0)\n"
    ).message.endswith(sentence)
    assert _failure(
        "Try(lambda: 1).except_star(ValueError, lambda p: 0).except_(ValueError, lambda e: 0)\n"
    ).message.endswith(sentence)


@pytest.mark.parametrize("kind", ["ExceptionGroup", "(ValueError, BaseExceptionGroup)"])
def test_except_star_refuses_a_group_class(kind: str) -> None:
    failure = _failure(f"Try(lambda: 1).except_star({kind}, lambda p: 0)\n")
    assert "#except_star catches the members of a group" in failure.message


def test_except_star_refuses_a_handler_that_is_no_block() -> None:
    failure = _failure("Try(lambda: 1).except_star(ValueError, 5)\n")
    assert "the handler must be a block" in failure.message


def test_an_executed_try_keeps_no_except_star_handler() -> None:
    attempt = Try(lambda: 1)
    attempt.run()
    attempt.except_star(MIRRORS["ValueError"], lambda p: 0)
    assert attempt._handlers == []


def test_an_awaited_try_splits_a_group(capsys: pytest.CaptureFixture[str]) -> None:
    async def boom() -> object:
        raise ExceptionGroup("boom", [ValueError("a"), TypeError("b")])

    async def handled(part: Error) -> object:
        return part

    attempt = (
        Try(boom)
        .except_star(MIRRORS["ValueError"], handled)
        .except_star(MIRRORS["TypeError"], lambda part: Str("t"))
    )
    assert asyncio.run(_awaited(attempt)) == Str("t")

    failing = Try(boom).except_star(
        MIRRORS["ValueError"], lambda part: _raise(OSError("h"))
    )
    with pytest.raises(BaseExceptionGroup) as info:
        asyncio.run(_awaited(failing))
    members = vars(BaseExceptionGroup)["exceptions"].__get__(info.value)
    assert [type(e) for e in members] == [OSError, ExceptionGroup]
    capsys.readouterr()


async def _awaited(attempt: Try) -> object:
    return await attempt


def _raise(exc: BaseException) -> object:
    raise exc


def test_a_built_group_answers_a_native_member_as_a_caught_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "Try(lambda: 1 / 0).except_(ZeroDivisionError, "
        'lambda e: ExceptionGroup("m", [e]).exceptions.at(0).print()).run()\n'
    )
    assert _out(source, capsys) == "ZeroDivisionError: division by zero\n"


def test_except_star_matches_a_native_member_through_its_mirror(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "Try(lambda: 1 / 0).except_(ZeroDivisionError, lambda e: "
        'Try(lambda: ExceptionGroup("m", [e]).raise_()).except_star('
        "ArithmeticError, lambda p: p.exceptions.at(0).kind().print()).run()).run()\n"
    )
    assert _out(source, capsys) == "ZeroDivisionError\n"


def test_an_error_on_a_native_group_answers_the_mirror_s_messages() -> None:
    caught: list[object] = []
    Try(lambda: _raise(ExceptionGroup("n", [ValueError("a"), KeyError("k")]))).except_(
        MIRRORS["ExceptionGroup"],
        lambda e: caught.append(e.split(MIRRORS["LookupError"])),
    ).run()
    (parts,) = caught
    assert isinstance(parts, Tuple)
    match, rest = parts._items
    assert isinstance(match, Error)
    assert isinstance(rest, Error)
    assert str(match) == "ExceptionGroup: n (1 sub-exception)"


def test_the_uncaught_report_lists_a_nested_group() -> None:
    group = MIRRORS["ExceptionGroup"](
        Str("outer"),
        [MIRRORS["ValueError"]("a"), ExceptionGroup("inner", [TypeError("b")])],
    )
    assert describe_uncaught(group) == (
        "ExceptionGroup: outer (2 sub-exceptions)\n"
        "  ValueError: a\n"
        "  ExceptionGroup: inner (1 sub-exception)\n"
        "    TypeError: b"
    )
    assert describe_uncaught(ValueError("x")) == "ValueError: x"


def test_a_lone_exception_stops_the_split_once_a_clause_took_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Try(lambda: ValueError.raise_("x")).except_star(ValueError, lambda p: "v".print())'
        '.except_star(TypeError, lambda p: "t".print()).run()\n'
    )
    assert _out(source, capsys) == "v\n"


def test_a_caught_group_lists_what_it_answers(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _GROUP + (
        "Try(lambda: g.raise_()).except_(ExceptionGroup, lambda e: "
        "list(e.dir().filter(lambda n: ['derive', 'exceptions', 'split', 'subgroup'].includes(n))).print()).run()\n"
    )
    assert _out(source, capsys) == "derive exceptions split subgroup\n"


def test_a_part_of_a_built_group_reads_as_the_group_does(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _GROUP + (
        "str(g.subgroup(ValueError)).print()\nstr(g.split(KeyError).at(1)).print()\n"
    )
    assert _out(source, capsys) == "boom (1 sub-exception)\nboom (2 sub-exceptions)\n"


_DERIVING = """
class Tagged(ExceptionGroup):
    def __init__(self, message, members):
        self.tag = message

    def derive(self, members):
        list(members.map(lambda each: each.class_name())).print()
        return Tagged("part", members)


group = Tagged("all", [
    ValueError(1), TypeError(2), Tagged("in", [ValueError(3), KeyError(4)])
])
"""


def test_a_program_s_derive_is_handed_a_list(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _DERIVING
        + """
group.add_note("seen")
parts = group.split(ValueError)
parts.do(lambda part: (part.tag, part.exceptions.len()).print())
group.subgroup(KeyError).tag.print()
group.subgroup(OSError).print()
group.subgroup(Tagged).is_identical(group).print()
"""
    )
    assert _out(source, capsys) == (
        "ValueError\nKeyError\nValueError Tagged\nTypeError Tagged\n"
        "part 2\npart 2\nKeyError\nTagged\npart\nNone\nTrue\n"
    )


def test_except_star_and_suppress_derive_their_parts(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Plain(ExceptionGroup):
    def derive(self, members):
        return Plain("part", members)


raising = lambda: Plain.raise_("all", [ValueError(1), TypeError(2)])
Try(raising).except_star(ValueError, lambda g: g.class_name().print()).except_star(
    TypeError, lambda g: g.class_name().print()
).run()
Try(
    lambda: With(lambda: Contextlib.suppress(ValueError)).do(lambda _: raising())
).except_(Plain, lambda g: g.class_name().print()).run()
"""
    assert _out(source, capsys) == "Plain\nPlain\nPlain\n"


def test_a_derive_that_answers_no_group_is_refused() -> None:
    source = """
class Broken(ExceptionGroup):
    def derive(self, members):
        return 3


Broken("all", [ValueError(1), TypeError(2)]).split(ValueError)
"""
    with pytest.raises(ExecutionError, match="derive must answer an ExceptionGroup"):
        Interpreter().run_source(source)
