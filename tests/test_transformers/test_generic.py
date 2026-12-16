"""`GenericTransformer` reads a class's type arguments through `specialized` (ADR 283)."""

from functools import partial

import pytest

from poop import Interpreter
from poop.transformers.generic import GenericTransformer
from poop.types._generic import specialized
from poop.types.int import Int
from poop.types.list import List
from poop.types.tuple import Tuple
from tests._support import rewritten

_rewritten = partial(rewritten, GenericTransformer())


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Box[int](3)", "_poop_specialized(Box, int)(3)"),
        ("Pair[str, int]('a', 1)", "_poop_specialized(Pair, (str, int))('a', 1)"),
        ("Typing.Box[int]()", "_poop_specialized(Typing.Box, int)()"),
        ("xs[1:2]()", "xs[1:2]()"),
        ("xs[1:2, 3]()", "xs[1:2, 3]()"),
        ("Box(3)", "Box(3)"),
        (
            "class C(*_poop_bases(Stack[int], Mixin)):\n    pass",
            "class C(*_poop_bases(_poop_specialized(Stack, int), Mixin)):\n    pass",
        ),
        ("class C(_poop_object):\n    pass", "class C(_poop_object):\n    pass"),
        (
            "class C(*other(Stack[int])):\n    pass",
            "class C(*other(Stack[int])):\n    pass",
        ),
        ("class C(*other):\n    pass", "class C(*other):\n    pass"),
        ("class C(*(Stack[int],)):\n    pass", "class C(*(Stack[int],)):\n    pass"),
    ],
    ids=[
        "a-call",
        "two-arguments",
        "a-dotted-class",
        "a-slice-stays",
        "a-slice-among-axes-stays",
        "a-plain-call",
        "a-base",
        "a-plain-base",
        "a-starred-call-of-another-function",
        "a-starred-name",
        "a-starred-tuple",
    ],
)
def test_a_specialization_is_read_through_specialized(
    source: str, expected: str
) -> None:
    assert _rewritten(source) == expected


def test_specialized_reads_type_arguments_off_a_class() -> None:
    assert specialized(list, int) == list[int]
    # `Pair[str, int]` hands its arguments over as a POOP tuple.
    arguments = Tuple(Int(1), Int(2))
    assert specialized(dict, arguments) == dict.__class_getitem__((Int(1), Int(2)))


def test_specialized_refuses_a_value() -> None:
    with pytest.raises(TypeError, match=r"^subscript obj\[key\] is forbidden"):
        specialized(List(Int(1)), Int(0))


@pytest.mark.parametrize(
    ("source", "printed"),
    [
        (
            "class Box[T](Object):\n"
            "    def __init__(self, item: T):\n"
            "        self.item = item\n"
            "b = Box[int](3)\n"
            "b.item.print()\n"
            "b.class_name().print()\n",
            "3\nBox\n",
        ),
        (
            "class Pair[K, V](Object):\n"
            "    def __init__(self, k, v):\n"
            "        self.k = k\n"
            "Pair[str, int]('a', 1).k.print()\n",
            "a\n",
        ),
        (
            "T = Typing.TypeVar('T')\n"
            "class Stack(Typing.Generic[T]):\n"
            "    def __init__(self):\n"
            "        self.items = [1]\n"
            "Stack[int]().items.print()\n",
            "1\n",
        ),
    ],
    ids=["one-argument", "two-arguments", "a-typing-generic"],
)
def test_a_generic_class_is_called_with_its_type_arguments(
    source: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(source)
    assert capsys.readouterr().out == printed


@pytest.mark.parametrize(
    "source",
    [
        "bases = [Object]\nclass X(bases[0]):\n    pass\n",
        "xs = [lambda: 1]\nxs[0]()\n",
    ],
    ids=["a-base-read-off-a-list", "a-block-read-off-a-list"],
)
def test_a_value_read_by_subscript_is_refused(source: str) -> None:
    with pytest.raises(
        Exception,
        match=r"subscript obj\[key\] is forbidden — use obj.at\(key\) instead",
    ):
        Interpreter().run_source(source)
