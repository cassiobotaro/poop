import select

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter

_PAIR = """
pair = Socket.socketpair()
a = pair.at(0)
b = pair.at(1)
"""


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_select_mirrors_every_public_name_of_python_s_module() -> None:
    from poop.types.select_ import Select  # noqa: PLC0415 — the class itself, to list it

    public = {n for n in dir(select) if not n.startswith("_")}
    assert {n for n in public if not hasattr(Select, n)} == set()


def test_select_answers_the_program_s_own_objects(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _PAIR
        + """
Select.select([a, b], [], [], 0).at(0).len().print()
b.sendall(b"x")
ready = Select.select([a, b], [a], [])
ready.at(0).at(0).is_identical(a).print()
ready.at(1).at(0).is_identical(a).print()
Select.select([a.fileno()], [], [], 0).at(0).at(0).print()
"""
    )
    out = _printed(source, capsys)
    assert out.startswith("0\nTrue\nTrue\n")


def test_poll_and_epoll_answer_the_ready_descriptors(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _PAIR
        + """
b.sendall(b"x")
p = Select.poll()
p.register(a, Select.POLLIN)
(p.poll(0).at(0).at(1) == Select.POLLIN).print()
p.modify(a, Select.POLLOUT)
p.unregister(a)
p.poll(0).len().print()
p.print()
e = Select.epoll()
e.register(a, Select.EPOLLIN)
e.poll(0).len().print()
e.closed.print()
e.close()
e.closed.print()
With(lambda: Select.epoll()).do(lambda f: f.fileno().is_instance(int).print())
Select.epoll.fromfd(Select.epoll().fileno()).print()
Select.error.is_identical(OSError).print()
Select.PIPE_BUF.print()
"""
    )
    assert _printed(source, capsys) == (
        "True\n0\n<select.poll object>\n1\nFalse\nTrue\nTrue\n"
        f"<select.epoll object>\nTrue\n{select.PIPE_BUF}\n"
    )


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            "Select()",
            "Select has no instances — send its functions to the class, as in Select.select([sock], [], [], 1.0)",
        ),
        ("Select.select([Io.StringIO()], [], [])", "UnsupportedOperation: fileno"),
        ("Select.select(3, [], [])", "#select expects a collection, got an int"),
        (
            "Select.select([3.5], [], [])",
            "#select's lists hold sockets, files and descriptors, got a float",
        ),
        ('Select.poll().register("x")', "#register cannot take a str"),
        ('Select.epoll("x")', "#epoll cannot take a str"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)
