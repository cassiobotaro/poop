import contextvars

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.contextvars_ import Contextvars

_USER = 'user = Contextvars.ContextVar("user", default="nobody")\n'


def _run(source: str) -> None:
    """`source` run in an empty context of its own.

    Every program in this process shares Python's context, so a variable one
    test, or the wording sweep, sets at the top level would still hold its
    value in the next.
    """
    contextvars.Context().run(Interpreter().run_source, source)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    _run(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        _run(source)
    return str(exc_info.value)


def _caught(kind: str, send: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _caught_after("", kind, send, capsys)


def _caught_after(
    setup: str, kind: str, send: str, capsys: pytest.CaptureFixture[str]
) -> str:
    return _printed(
        _USER
        + setup
        + f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_contextvars_mirrors_every_name_of_contextvars_s_all() -> None:
    mirrored = {name for name in vars(Contextvars) if is_message(name)}
    assert mirrored == set(contextvars.__all__)


def test_contextvars_is_named_contextvars(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Contextvars.name().print()", capsys) == "Contextvars\n"


def test_contextvars_has_no_instances() -> None:
    assert (
        "TypeError: Contextvars has no instances — send its functions to the "
        'class, as in Contextvars.ContextVar("user")'
    ) in _refusal("Contextvars()")


def test_contextvars_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Contextvars = 1")


def test_a_variable_answers_its_default_then_what_was_set(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _USER
        + """
user.name.print()
user.get().print()
user.set("ana")
user.get().print()
user.get("fallback").print()
"""
    )
    assert _printed(source, capsys) == "user\nnobody\nana\nana\n"


def test_get_takes_a_default_where_the_variable_has_none(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = 'Contextvars.ContextVar("x").get("fallback").print()'
    assert _printed(source, capsys) == "fallback\n"


def test_a_variable_with_no_value_is_a_lookup_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _caught("LookupError", 'Contextvars.ContextVar("x").get()', capsys)
        == "<ContextVar name='x'> has no value in this context and no default\n"
    )


def test_reset_puts_back_the_value_a_token_replaced(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _USER
        + """
first = user.set("ana")
second = user.set("bia")
second.old_value.print()
second.var.is_identical(user).print()
user.reset(second)
user.get().print()
user.reset(first).print()
user.get().print()
first.old_value.is_identical(Contextvars.Token.MISSING).print()
"""
    )
    assert _printed(source, capsys) == "ana\nTrue\nana\nNone\nnobody\nTrue\n"


def test_a_token_entered_by_with_resets_its_variable(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _USER
        + """
With(lambda: user.set("ana")).do(lambda token: [
    user.get().print(),
    token.old_value.print(),
])
user.get().print()
"""
    )
    assert _printed(source, capsys) == "ana\n<Token.MISSING>\nnobody\n"


def test_a_token_is_used_once(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _caught_after(
            'token = user.set("ana")\nuser.reset(token)\n',
            "RuntimeError",
            "user.reset(token)",
            capsys,
        )
        == "#reset was already sent this token of <ContextVar name='user'>\n"
    )


def test_a_token_resets_only_its_own_variable(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _caught(
        "ValueError",
        'user.reset(Contextvars.ContextVar("other").set(1))',
        capsys,
    ) == (
        "#reset expects a token of <ContextVar name='user'>, "
        "got one of <ContextVar name='other'>\n"
    )


def test_a_token_resets_only_in_its_own_context(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _caught(
        "ValueError",
        'user.reset(Contextvars.Context().run(lambda: user.set("ana")))',
        capsys,
    ) == (
        "#reset expects a token set in this context, got one of "
        "<ContextVar name='user'> set in another\n"
    )


def test_a_token_has_no_constructor() -> None:
    assert (
        "TypeError: Token has no constructor — a ContextVar answers one to set, "
        'as in user.set("ana")'
    ) in _refusal("Contextvars.Token()")


def test_run_keeps_what_the_block_sets_in_the_context(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _USER
        + """
ctx = Contextvars.copy_context()
ctx.run(lambda name: user.set(name), "ana")
ctx.at(user).print()
ctx.run(lambda: user.get()).print()
user.get().print()
"""
    )
    assert _printed(source, capsys) == "ana\nana\nnobody\n"


def test_a_context_is_read_with_dict_s_spelling(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _USER
        + """
other = Contextvars.ContextVar("other")
user.set("ana")
ctx = Contextvars.copy_context()
ctx.includes(user).print()
ctx.includes(other).print()
ctx.get(other).print()
ctx.get(other, 0).print()
ctx.get(user).print()
ctx.len().print()
ctx.keys().at(0).is_identical(user).print()
ctx.values().print()
ctx.items().at(0).at(1).print()
ctx.iter().next().name.print()
"""
    )
    assert _printed(source, capsys) == (
        "True\nFalse\nNone\n0\nana\n1\nTrue\nana\nana\nuser\n"
    )


def test_a_new_context_is_empty(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        _USER
        + """
user.set("ana")
ctx = Contextvars.Context()
ctx.len().print()
ctx.run(lambda: user.get()).print()
"""
    )
    assert _printed(source, capsys) == "0\nnobody\n"


def test_a_copy_is_its_own_context(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        _USER
        + """
ctx = Contextvars.copy_context()
copied = ctx.copy()
copied.run(lambda: user.set("ana"))
ctx.includes(user).print()
copied.at(user).print()
"""
    )
    assert _printed(source, capsys) == "False\nana\n"


def test_a_missing_variable_is_a_key_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _caught("KeyError", "Contextvars.Context().at(user)", capsys)
        == "Context has no key <ContextVar name='user'>\n"
    )


def test_run_cannot_reenter_its_own_context(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _caught_after(
            "ctx = Contextvars.Context()\n",
            "RuntimeError",
            "ctx.run(lambda: ctx.run(lambda: 1))",
            capsys,
        )
        == "#run cannot enter a Context a block already runs in\n"
    )


def test_run_lets_another_runtime_error_through(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # A message handed as the block raises from POOP's own code, with no
    # frame of the program's under `run`: its sentence is kept, not reworded
    # as a re-entry.
    assert (
        _caught("RuntimeError", "Contextvars.Context().run(Async.current_task)", capsys)
        == "no running event loop — send #current_task inside an async method\n"
    )


def test_each_task_runs_in_a_copy_of_the_context(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _USER
        + """
class Job(object):
    async def show(self, name):
        user.set(name)
        Async.sleep(0).await_()
        user.get().print()

    async def main(self):
        user.set("main")
        Async.gather(self.show("one"), self.show("two")).await_()
        user.get().print()


Async.run(Job().main())
user.get().print()
"""
    )
    assert _printed(source, capsys) == "one\ntwo\nmain\nnobody\n"


@pytest.mark.parametrize(
    ("send", "expected"),
    [
        ("Contextvars.ContextVar(1)", "#ContextVar's name must be a str, got an int"),
        (
            "Contextvars.ContextVar()",
            '#ContextVar expects a name, as in Contextvars.ContextVar("user")',
        ),
        ("user.reset(1)", "#reset expects a Token, got an int"),
        ("Contextvars.Context().at(1)", "#at expects a ContextVar, got an int"),
        ("Contextvars.Context().get(1)", "#get expects a ContextVar, got an int"),
        (
            "Contextvars.Context().includes(1)",
            "#includes expects a ContextVar, got an int",
        ),
        (
            "Contextvars.Context().run(1)",
            "#run expects a block, got an int — write .run(lambda: …)",
        ),
    ],
)
def test_a_wrong_argument_is_refused_in_poop_s_words(
    send: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("TypeError", send, capsys) == expected + "\n"


def test_each_value_prints_its_kind(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        _USER
        + """
user.print()
user.set("ana").print()
Contextvars.copy_context().print()
Contextvars.Token.MISSING.print()
"""
    )
    assert _printed(source, capsys) == (
        "<ContextVar name='user'>\n"
        "<Token var=<ContextVar name='user'>>\n"
        "<Context>\n"
        "<Token.MISSING>\n"
    )
