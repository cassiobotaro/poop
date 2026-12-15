"""`ScopeTracker` resolves a name as Python does (ADR 276)."""

import ast

import pytest

from poop.validators._scopes import ScopeTracker


class _Reads(ScopeTracker):
    """Records, for each read of `name`, whether a binding answers it."""

    def __init__(self) -> None:
        super().__init__()
        self.answers: list[bool] = []

    def visit_Name(self, node: ast.Name) -> None:
        if node.id == "name" and isinstance(node.ctx, ast.Load):
            self.answers.append(self.is_bound(node.id))


def _answers(source: str) -> list[bool]:
    reads = _Reads()
    reads.visit(ast.parse(source))
    return reads.answers


@pytest.mark.parametrize(
    "source",
    [
        pytest.param(
            "class C:\n    def m(self, *name):\n        return name", id="vararg"
        ),
        pytest.param(
            "class C:\n    def m(self, **name):\n        return name", id="kwarg"
        ),
        pytest.param(
            "class C:\n    def m(self, name, /):\n        return name", id="posonly"
        ),
        pytest.param("f = lambda name=1: name", id="block parameter with a default"),
        pytest.param(
            "f = lambda *, k, name=1: name", id="keyword-only block parameter"
        ),
        pytest.param("type name = int\nx = name", id="type alias"),
        pytest.param("class name:\n    pass\nx = name", id="class"),
        pytest.param(
            "class C:\n    def m(self, *, k, name=1):\n        return name",
            id="keyword-only parameter after one with no default",
        ),
        pytest.param("(name := 3)\nx = name", id="walrus"),
    ],
)
def test_a_bound_name_is_answered(source: str) -> None:
    assert all(_answers(source))


@pytest.mark.parametrize(
    "source",
    [
        pytest.param(
            "class C:\n    name = 1\n    def m(self):\n        return name",
            id="class field in a method",
        ),
        pytest.param(
            "class C:\n    def m(self, name=name):\n        return 1",
            id="default read outside",
        ),
        pytest.param("@name\nclass C:\n    name = 1", id="class decorator"),
        pytest.param("class C(name):\n    name = 1", id="base"),
        pytest.param("class C(metaclass=name):\n    name = 1", id="class keyword"),
        pytest.param(
            "class C:\n    @name\n    def m(self, name):\n        return 1",
            id="method decorator",
        ),
        pytest.param("f = lambda x=name: lambda name: 1", id="block default"),
        pytest.param(
            "class C:\n    def m(self, *, j, k=name):\n        name = 1",
            id="keyword-only default",
        ),
        pytest.param(
            "class C:\n    def name(self):\n        return name",
            id="method's own name inside it",
        ),
        pytest.param(
            "class C:\n    def m(self) -> name:\n        return 1",
            id="return annotation",
        ),
    ],
)
def test_an_unbound_name_is_not(source: str) -> None:
    assert _answers(source) == [False]
