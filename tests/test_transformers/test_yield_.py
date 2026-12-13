from functools import partial

import pytest

from poop.transformers.yield_ import YieldTransformer
from tests._support import rewritten

_rewritten = partial(rewritten, YieldTransformer())


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("yield x", "_poop_received((yield x))"),
        ("got = yield", "got = _poop_received((yield))"),
        ("r = yield from g", "r = _poop_received((yield from g))"),
        (
            "_poop_block(lambda n: (yield n))",
            "_poop_generating_block(lambda n: _poop_received((yield n)))",
        ),
        # A block nested in the yielding one is its own.
        (
            "_poop_block(lambda: _poop_block(lambda: (yield 1)))",
            "_poop_block(lambda: _poop_generating_block(lambda: "
            "_poop_received((yield 1))))",
        ),
        ("_poop_block(lambda n: n)", "_poop_block(lambda n: n)"),
        ("other(lambda: (yield 1))", "other(lambda: _poop_received((yield 1)))"),
    ],
    ids=[
        "a-yield",
        "a-bare-yield",
        "yield-from",
        "a-yielding-block",
        "a-nested-block",
        "a-plain-block",
        "a-lambda-not-yet-a-block",
    ],
)
def test_yield_rewrite(source: str, expected: str) -> None:
    assert _rewritten(source) == expected
