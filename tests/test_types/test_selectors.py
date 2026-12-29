"""What `test_python_parity.py`'s program of `Selectors` does not show."""

import selectors
import sys
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.selectors_ import Selectors

if TYPE_CHECKING:
    from pathlib import Path

_READY = """
a, b = Socket.socketpair()
s = Selectors.DefaultSelector()
"""


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(_READY + source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(_READY + source)
    return str(exc_info.value)


def test_selectors_mirrors_every_name_of_python_s_module() -> None:
    # What the module imports for itself is no name of its own.
    borrowed = {"ABCMeta", "Mapping", "abstractmethod", "math", "namedtuple"}
    borrowed |= {"select", "sys"}
    public = {n for n in dir(selectors) if is_message(n)} - borrowed
    assert {n for n in vars(Selectors) if is_message(n)} == public


def test_the_default_selector_is_the_one_python_picks() -> None:
    assert Selectors.DefaultSelector.__name__ == selectors.DefaultSelector.__name__


def test_a_file_is_registered_as_itself(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    source = f"""
f = Path("{tmp_path}/a").open("w")
key = Selectors.SelectSelector().register(f, Selectors.EVENT_WRITE)
key.fileobj.is_identical(f).print()
"""
    assert _printed(source, capsys) == "True\n"


def test_an_object_of_the_program_s_is_registered_by_its_fileno(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Line:
    def __init__(self, sock): self.sock = sock
    def fileno(self): return self.sock.fileno()
s.register(Line(a), Selectors.EVENT_WRITE, "mine")
s.select(1).at(0).at(0).data.print()
"""
    assert _printed(source, capsys) == "mine\n"


def test_an_error_a_fileno_raises_is_the_program_s() -> None:
    source = """
class Line:
    def fileno(self): return ValueError("mine").raise_()
s.register(Line(), 1)
"""
    assert "mine" in _refusal(source)


def test_the_map_answers_a_mapping_s_messages(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
key = s.register(a, 1)
m = s.get_map()
(m.keys().includes(a.fileno()), m.values().len(), m.iter().next() == a.fileno()).print()
m.items().do(lambda fd, k: (k == key).print())
(m == 5, dict(m) == m, m.get(b, "none")).print()
(str(m).startswith("<selectors._SelectorMapping object at 0x")).print()
"""
    assert _printed(source, capsys) == "True 1 True\nTrue\nFalse True none\nTrue\n"


@pytest.mark.skipif(sys.platform != "linux", reason="epoll is Linux's")
def test_an_epoll_selector_has_a_descriptor(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed("(s.fileno() > 2).print()", capsys) == "True\n"


@pytest.mark.parametrize(
    ("source", "said"),
    [
        ("Selectors()", "Selectors has no instances — send its functions to the class, as in Selectors.DefaultSelector()"),
        ("s.get_map().class_()()", "SelectorMapping has no constructor — a selector's get_map answers it"),
        ('s.register(a, "r")', "#register cannot take a socket and a str"),
        ('s.select("soon")', "#select cannot take a str"),
        ('s.register("a", 1)', "Invalid file object: 'a'"),
        ("s.get_map().at(5)", "5 is not registered"),
    ],
)  # fmt: skip
def test_a_refusal_is_poop_s(source: str, said: str) -> None:
    assert said in _refusal(source)


@pytest.mark.parametrize(
    "message", ["register(1, 1)", "unregister(1)", "select()", "get_map()"]
)
def test_what_a_selector_leaves_out_is_not_implemented(message: str) -> None:
    source = f"""
class Mine(Selectors.BaseSelector):
    def register(self, f, e, d=None): return super().register(f, e, d)
    def unregister(self, f): return super().unregister(f)
    def select(self, t=None): return super().select(t)
    def get_map(self): return super().get_map()
Try(lambda: Mine().{message}).except_(NotImplementedError, lambda e: ValueError("so").raise_()).run()
"""
    assert "so" in _refusal(source)
