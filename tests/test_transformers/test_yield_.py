from functools import partial

import pytest

from poop.interpreter import Interpreter
from poop.transformers.yield_ import YieldTransformer
from tests._support import rewritten

_rewritten = partial(rewritten, YieldTransformer())


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("yield x", "_poop_received((yield x))"),
        ("got = yield", "got = _poop_received((yield _poop_none))"),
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


def test_a_bare_yield_hands_out_poop_s_none(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Python's own `None` answered no message (ADR 300).
    Interpreter().run_source("""
class G(Object):
    def bare(self):
        yield

    @Contextlib.contextmanager
    def managed(self):
        yield

    async def waited(self):
        yield

    async def walk(self):
        self.waited().anext().await_().is_none().print()

G().bare().next().is_none().print()
(lambda: (yield))().next().is_none().print()
With(lambda: G().managed()).do(lambda v: v.is_none().print())
Async.run(G().walk())
""")
    assert capsys.readouterr().out == "True\n" * 4
