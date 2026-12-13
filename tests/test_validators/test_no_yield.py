import ast

import pytest

from poop.errors import ValidationError
from poop.validators.no_yield import NoYieldValidator


@pytest.mark.parametrize(
    "source",
    [
        "class Foo:\n    def m(self):\n        yield 1",
        "class Foo:\n    def m(self):\n        yield from [1, 2]",
        "f = lambda: (yield 1)",
        # A block in an async method is a function of its own.
        "class Foo:\n    async def m(self):\n        f = lambda: (yield 1)",
        "class Foo:\n    async def m(self):\n        yield 1",
        "class Foo:\n    async def m(self):\n        x = yield",
    ],
    ids=[
        "yield",
        "yield-from",
        "in-a-block",
        "a-block-in-an-async-method",
        "yield-in-an-async-method",
        "a-yield-expression-in-an-async-method",
    ],
)
def test_yield_passes(source: str) -> None:
    NoYieldValidator().validate(ast.parse(source))


def test_yield_from_in_an_async_method_is_refused() -> None:
    with pytest.raises(ValidationError) as exc_info:
        NoYieldValidator().validate(
            ast.parse("class Foo:\n    async def m(self):\n        yield from [1]")
        )
    assert exc_info.value.message == (
        "yield from in an async method is forbidden, as in Python — "
        "yield each value with yield"
    )


def test_yield_carries_line_number() -> None:
    tree = ast.parse("x = 1\nclass Foo:\n    async def m(self):\n        yield from x")
    with pytest.raises(ValidationError) as exc_info:
        NoYieldValidator().validate(tree)
    assert exc_info.value.lineno == 4


def test_a_method_in_an_async_method_s_class_is_its_own() -> None:
    source = (
        "class Foo:\n    async def m(self):\n        pass\n"
        "    def g(self):\n        yield from [1]"
    )
    NoYieldValidator().validate(ast.parse(source))
