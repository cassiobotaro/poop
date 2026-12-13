from functools import partial

import pytest

from poop.transformers.del_ import DelTransformer
from tests._support import rewritten

_rewritten = partial(rewritten, DelTransformer())


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("del a", "del a"),
        ("del a.b", "_poop_del_attr(a, 'b')"),
        # Left to right, as Python removes them, names kept together.
        ("del a, b, c.d, e", "del a, b\n_poop_del_attr(c, 'd')\ndel e"),
        ("del (a.b, [c.d])", "_poop_del_attr(a, 'b')\n_poop_del_attr(c, 'd')"),
        # The compiler mangles `self.__n` in a class body; a `str` it never
        # sees, so the rewrite mangles it.
        (
            "class _Box:\n    def m(self):\n        del self.__n",
            "class _Box:\n\n    def m(self):\n        _poop_del_attr(self, '_Box__n')",
        ),
        (
            "class C:\n    def m(self):\n        del self.__n__",
            "class C:\n\n    def m(self):\n        _poop_del_attr(self, '__n__')",
        ),
        ("del a.__n", "_poop_del_attr(a, '__n')"),
        (
            "class __:\n    def m(self):\n        del self.__n",
            "class __:\n\n    def m(self):\n        _poop_del_attr(self, '__n')",
        ),
    ],
    ids=[
        "a-name",
        "an-attribute",
        "mixed-in-order",
        "nested-targets",
        "mangled-in-a-class",
        "a-dunder-is-not-mangled",
        "no-class-no-mangling",
        "an-all-underscore-class",
    ],
)
def test_del_rewrite(source: str, expected: str) -> None:
    assert _rewritten(source) == expected
