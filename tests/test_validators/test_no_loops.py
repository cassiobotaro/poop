import ast

import pytest

from poop.errors import ValidationError
from poop.validators.no_loops import NoLoopsValidator


def test_for_loop_raises_validation_error() -> None:
    tree = ast.parse("for i in range(10):\n    pass")
    with pytest.raises(ValidationError, match="for loops"):
        NoLoopsValidator().validate(tree)


def test_while_loop_raises_validation_error() -> None:
    tree = ast.parse("while True:\n    pass")
    with pytest.raises(ValidationError, match="while loops"):
        NoLoopsValidator().validate(tree)


def test_for_loop_carries_line_number() -> None:
    tree = ast.parse("x = 1\nfor i in range(10):\n    pass")
    with pytest.raises(ValidationError) as exc_info:
        NoLoopsValidator().validate(tree)
    assert exc_info.value.lineno == 2


def test_while_loop_carries_line_number() -> None:
    tree = ast.parse("x = 1\nwhile True:\n    pass")
    with pytest.raises(ValidationError) as exc_info:
        NoLoopsValidator().validate(tree)
    assert exc_info.value.lineno == 2


def test_nested_for_inside_function_is_rejected() -> None:
    source = "def foo():\n    for i in range(10):\n        pass"
    tree = ast.parse(source)
    with pytest.raises(ValidationError):
        NoLoopsValidator().validate(tree)


def test_async_for_loop_raises_validation_error() -> None:
    source = (
        "class P:\n    async def m(self):\n        async for i in xs:\n            pass"
    )
    with pytest.raises(ValidationError) as exc_info:
        NoLoopsValidator().validate(ast.parse(source))
    assert exc_info.value.message == (
        "async for loops are forbidden — use stream.do(lambda x: …).await_() "
        "or Async.for_each(stream, lambda x: …).await_()"
    )


def test_error_message_suggests_do_block() -> None:
    tree = ast.parse("for i in range(10):\n    pass")
    with pytest.raises(ValidationError, match="do"):
        NoLoopsValidator().validate(tree)
