"""What a class says makes its instances again, written by `Pickle`
(`doc/adr/0308-pickle-writes-what-a-class-reduces-to.md`)."""

import pickle
import random

import pytest

from poop.interpreter import Interpreter

_CLASSES = """
class Reduced(Object):
    def __init__(self, x):
        self.x = x

    def __reduce__(self):
        return (Reduced, (99,))

class Extended(Object):
    def __init__(self, x):
        self.x = x

    def __reduce_ex__(self, protocol):
        return (Extended, (protocol,), {"me": self, "xs": [1]})

class Filled(Object):
    def __init__(self):
        self.xs = []
        self.d = {}

    def append(self, x):
        self.xs.append(x)

    def __setitem__(self, key, value):
        self.d.at_put(key, value)

    def __reduce__(self):
        return (Filled, (), None, [1, [2]].iter(), {"a": (1,)}.items().iter())

class One(Object):
    def __init__(self):
        self.xs = []

    def append(self, x):
        self.xs.append(x)

    def __reduce__(self):
        return (One, (), None, [1].iter())

class Stated(Object):
    def __init__(self, x):
        self.x = x
        self.cache = 5

    def __getstate__(self):
        return {"x": self.x}

class Packed(Object):
    def __init__(self, x):
        self.x = x

    def __getstate__(self):
        return (self.x, [self.x])

    def __setstate__(self, state):
        self.x = state

class Stateless(Object):
    def __init__(self):
        self.x = 1

    def __getstate__(self):
        return None

class Stack(list):
    def __reduce__(self):
        return (Stack, (), None, self.iter())

class Wrong(Object):
    def __reduce__(self):
        return "Wrong"

class Dice(Random.Random):
    pass
"""


def _shown(expression: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(f"{_CLASSES}\n{expression}.repr().print()")
    return capsys.readouterr().out.rstrip("\n")


@pytest.mark.parametrize("protocol", range(pickle.HIGHEST_PROTOCOL + 1))
@pytest.mark.parametrize(
    ("made", "read", "answer"),
    [
        ("Reduced(1)", "x", "99"),
        ("Extended(1)", "xs", "[1]"),
        ("Extended(1)", "me.me.class_name()", "'Extended'"),
        ("Filled()", "xs", "[1, [2]]"),
        ("Filled()", "d", "{'a': (1,)}"),
        ("One()", "xs", "[1]"),
        ("Stated(1)", "x", "1"),
        ("Stated(1)", 'has_attr("cache")', "False"),
        ("Packed(3)", "x", "(3, [3])"),
        ("Stateless()", 'has_attr("x")', "False"),
        ("Stack([1, 2])", "class_name()", "'Stack'"),
        ("Stack([1, 2])", "len()", "2"),
    ],
)
def test_a_class_says_what_makes_it_again(
    protocol: int, made: str, read: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    expression = f"Pickle.loads(Pickle.dumps({made}, {protocol})).{read}"
    assert _shown(expression, capsys) == answer


@pytest.mark.parametrize(
    ("protocol", "handed"),
    [("0", 0), ("-1", pickle.HIGHEST_PROTOCOL), ("None", pickle.DEFAULT_PROTOCOL)],
)
def test_the_protocol_is_what_the_class_is_handed(
    protocol: str, handed: int, capsys: pytest.CaptureFixture[str]
) -> None:
    expression = f"Pickle.loads(Pickle.dumps(Extended(1), {protocol})).x"
    assert _shown(expression, capsys) == str(handed)


def test_what_does_not_say_how_to_make_it_is_refused() -> None:
    with pytest.raises(Exception, match="cannot pickle a Wrong — it must reduce to"):
        Interpreter().run_source(f"{_CLASSES}\nPickle.dumps(Wrong())")


@pytest.mark.parametrize("made", ["Random.Random(3)", "Dice(3)"])
def test_a_generator_is_written_with_its_state(
    made: str, capsys: pytest.CaptureFixture[str]
) -> None:
    native = random.Random(3)  # noqa: S311
    native.random()
    source = f"""{_CLASSES}
g = {made}
g.random()
h = Pickle.loads(Pickle.dumps(g))
c = Copy.copy(g)
d = Copy.deepcopy(g)
(h.class_name() == g.class_name()).print()
[g.random(), h.random(), c.random(), d.random()].repr().print()
"""
    Interpreter().run_source(source)
    drawn = native.random()
    assert capsys.readouterr().out == f"True\n{[drawn] * 4}\n"


def test_python_and_poop_read_each_others_generator(
    capsys: pytest.CaptureFixture[str],
) -> None:
    native = random.Random(5)  # noqa: S311
    data = pickle.dumps(native)
    Interpreter().run_source(f"Pickle.loads({data!r}).random().print()")
    Interpreter().run_source("Pickle.dumps(Random.Random(5)).print()")
    shown, written = capsys.readouterr().out.split("\n", 1)
    assert float(shown) == native.random()
    assert written.rstrip("\n") == repr(data)
