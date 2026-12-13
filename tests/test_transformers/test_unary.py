from functools import partial

import pytest

from poop.transformers.unary import UnaryTransformer
from tests._support import rewritten

_rewritten = partial(rewritten, UnaryTransformer())


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("-x", "x.negated()"),
        ("+x", "x.positive()"),
        ("-5", "-5"),
        ("-2.5", "-2.5"),
        ("-1j", "-1j"),
        ("+5", "5 .positive()"),
        ("-True", "True .negated()"),
        ("-(-x)", "x.negated().negated()"),
        ("-(a + b)", "(a + b).negated()"),
        ("not x", "not x"),
        ("~x", "~x"),
    ],
    ids=[
        "minus-a-name",
        "plus-a-name",
        "a-negative-int-literal",
        "a-negative-float-literal",
        "a-negative-complex-literal",
        "plus-a-literal",
        "minus-a-bool",
        "nested",
        "an-expression",
        "not-is-untouched",
        "invert-is-untouched",
    ],
)
def test_unary_rewrite(source: str, expected: str) -> None:
    assert _rewritten(source) == expected
