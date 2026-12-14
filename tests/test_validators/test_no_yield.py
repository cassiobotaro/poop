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


@pytest.mark.parametrize(
    "source",
    [
        "yield 1",
        "cm = Contextlib.contextmanager(lambda n: (yield n * 2))",
        "xs.do(lambda x: other(lambda: (yield x)))",
        "xs.do(lambda x: x)\ng = lambda: (yield 1)",
        "Try(lambda: 1).except_(Error, lambda e: 2).run()",
        "class Foo:\n    def m(self, xs):\n        xs.do(lambda x: x)\n        yield 1",
        "xs.do(lambda x: x.print())\nclass Foo:\n    def m(self):\n        yield 1",
    ],
    ids=[
        "a-yield-outside-any-function",
        "a-block-a-message-turns-into-a-manager",
        "a-block-inside-a-loop-s-block-sent-elsewhere",
        "a-block-after-a-loop",
        "a-try-whose-blocks-do-not-yield",
        "a-method-yielding-beside-a-loop",
        "a-method-after-a-loop",
    ],
)
def test_a_yield_a_message_does_not_run_passes(source: str) -> None:
    NoYieldValidator().validate(ast.parse(source))


@pytest.mark.parametrize(
    ("source", "runner"),
    [
        ("xs.do(lambda x: (yield x))", "#do"),
        ("(lambda: go).while_true(lambda: (yield 1))", "#while_true"),
        ("flag.if_true(lambda: (yield 1))", "#if_true"),
        ("flag.if_true_if_false(lambda: 1, lambda: (yield 2))", "#if_true_if_false"),
        ("flag.if_true_if_false(true_block=lambda: (yield 1))", "#if_true_if_false"),
        ("x.if_none(lambda: (yield from xs))", "#if_none"),
        ("Try(lambda: (yield 1)).run()", "Try"),
        ("Try(lambda: 1).except_(Error, lambda e: (yield e)).run()", "#except_"),
        ("flag.and_(lambda: (yield 1))", "#and_"),
        (
            "class Foo:\n    async def m(self, xs):\n"
            "        xs.do(lambda x: (yield from x))",
            "#do",
        ),
    ],
    ids=[
        "do",
        "while-true",
        "if-true",
        "the-second-block",
        "a-keyword-block",
        "yield-from",
        "try",
        "a-try-clause",
        "and",
        "in-an-async-method",
    ],
)
def test_a_yield_in_a_block_a_message_runs_is_refused(source: str, runner: str) -> None:
    with pytest.raises(ValidationError) as exc_info:
        NoYieldValidator().validate(ast.parse(source))
    assert exc_info.value.message == (
        f"yield in a block sent to {runner} makes the block a generator "
        f"{runner} never walks, so the method yields nothing — yield from "
        "the method itself, as in yield from xs.select(lambda x: …)"
    )
