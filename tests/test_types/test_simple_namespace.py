import operator
import pickle
import types
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter

if TYPE_CHECKING:
    import pathlib


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def test_an_attribute_stands_in_front_of_the_message(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'n = SimpleNamespace(name="ana", hash=3)\n'
        "(n.name, n.hash).print()\n"
        "del n.name\n"
        "n.print()\n"
    )
    assert _printed(source, capsys) == "ana 3\nnamespace(hash=3)\n"


def test_a_private_name_is_held_and_shown(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = 'SimpleNamespace({"_held": 1, "__dict__": 2, "a": 3}).print()'
    assert _printed(source, capsys) == "namespace(_held=1, __dict__=2, a=3)\n"


class _Foreign:
    """Written as a global POOP reads in a process of its own."""

    def __reduce__(self) -> tuple[object, tuple[int, int]]:
        return operator.add, (1, 2)


def test_pickle_reads_python_s_and_writes_one_python_reads(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    alone = types.SimpleNamespace(a=(1, 2))
    beside = types.SimpleNamespace(a=_Foreign(), b=types.SimpleNamespace(c={3}))
    (tmp_path / "alone").write_bytes(pickle.dumps(alone))
    (tmp_path / "beside").write_bytes(pickle.dumps(beside))
    source = (
        'Pickle.loads(Path("alone").read_bytes()).print()\n'
        'Pickle.loads(Path("beside").read_bytes()).print()\n'
        "n = SimpleNamespace(a=[1])\n"
        "n.me = n\n"
        'Path("ours").write_bytes(Pickle.dumps(n))\n'
    )
    assert _printed(source, capsys) == (
        "namespace(a=(1, 2))\nnamespace(a=3, b=namespace(c={3}))\n"
    )
    ours = pickle.loads((tmp_path / "ours").read_bytes())  # noqa: S301 — written just above
    assert type(ours) is types.SimpleNamespace
    assert ours.a == [1]
    assert ours.me is ours


@pytest.mark.parametrize(
    ("source", "said"),
    [
        ("SimpleNamespace(5)", "#SimpleNamespace expects a collection, got an int"),
        ("SimpleNamespace([5])", "#SimpleNamespace expects key/value pairs, got an int among them"),
        ("SimpleNamespace({1: 2})", "SimpleNamespace's names must be strs, got an int"),
        ("SimpleNamespace(a=1).b", "SimpleNamespace does not understand #b"),
        ("{SimpleNamespace(): 1}", "unhashable type: 'SimpleNamespace'"),
    ],
)  # fmt: skip
def test_a_refusal_is_poop_s(source: str, said: str) -> None:
    assert said in _refusal(source)
