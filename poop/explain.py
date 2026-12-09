"""The constructs `:explain` covers, and the snippet that shows each to the validators.

An explanation is the validators' own sentence for a construct, so the two
cannot drift apart: a topic maps to a minimal program that uses the construct,
and whoever asks runs that program through the validators. The REPL's
`:explain` asks, and so does a syntax hint that speaks for a validator
(`poop/syntax_hints.py`).
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from poop.validators import Validator


def forbidden_calls(validators: Iterable[Validator]) -> frozenset[str]:
    """The builtins `:explain` covers by running `<name>(x)` through validators.

    The explanation is the validator's own message, so the two can never
    drift apart. The topic list is derived from the same validators for the
    same reason: hand-maintained, it would fall behind, and a missing topic
    does not fail quietly — it answers "it may simply be allowed" about a
    banned name. Read off the interpreter the REPL was handed, so an injected
    set explains its own bans.
    """
    return frozenset(*getattr(validator, "forbidden", ()) for validator in validators)


# Forbidden statements and operators need a minimal valid snippet.
SNIPPETS: dict[str, str] = {
    "if": "if x:\n    pass",
    "ternary": "x if y else z",
    "for": "for i in x:\n    pass",
    "while": "while x:\n    pass",
    "comprehension": "[i for i in x]",
    "def": "def f():\n    pass",
    "assert": "assert x",
    "raise": "raise ValueError(x)",
    "try": "try:\n    pass\nexcept Exception:\n    pass\n"
    "try:\n    pass\nexcept* Exception:\n    pass",
    "with": "with x:\n    pass",
    "not": "not x",
    "and": "x and y",
    "or": "x or y",
    "in": "x in y",
    "is": "x is y",
    "del": "del x",
    "global": "class C:\n    def m(self):\n        global x",
    "yield": "class C:\n    def m(self):\n        yield x",
    # Bare `await x` parses; only compile() rejects it.
    "await": "await x",
    # Every misuse no_misplaced_await words, each listed by `validate_all`.
    "await_": "x.await_()\n"
    "class C:\n"
    "    async def m(self):\n"
    "        f(lambda: x.await_())\n"
    "        x.await_(1)\n"
    "        g = x.await_\n"
    "    def await_(self):\n"
    "        pass",
    "walrus": "(x := 1)",
    # A decorator no_decorator refuses — `@staticmethod` and its two siblings
    # are allowed, so a snippet using one would explain nothing.
    # Both sentences: on a method, and on a class, which takes `@dataclass`.
    "decorator": "class C:\n    @twice\n    def m():\n        pass\n"
    "@twice\nclass D:\n    pass",
    "match": "match x:\n    case _:\n        pass",
    "fstring": 'f"{x}"',
    # All four messages `no_subscript` composes. A load alone would show a
    # reader who wrote `xs[0] = 9`, was told to use `obj.at_put(key, value)`
    # and typed `:explain subscript` to learn more the reading substitute —
    # the one a writer must never be handed. `validate_all` collects every
    # error and `_meta_explain` prints them all, so each spelling is listed.
    "subscript": "x[0]\nx[0] = 1\nx[1:2]\nx[1:2] = y",
    "import": "import sys",
    "invert": "~x",
    # `-x` on a Name, not on a literal: no_unary_minus allows `-1`.
    "unary_minus": "-x",
    "unary_plus": "+x",
    "type_alias": "type X = int",
    "type_params": "class C[T]:\n    pass",
    "class_keyword": "class C(metaclass=M):\n    pass",
    "dunder_def": "class C:\n    def __getattr__(self, name):\n        pass\n"
    "    async def __str__(self):\n        pass",
    "dunder": "x.__dict__",
    "private": "x._value",
    # A bare mention, not `@property`: the decorator is the one position
    # no_class_machinery leaves open, so a snippet using it explains nothing.
    "property": "p = property",
}


def snippet_for(construct: str, calls: frozenset[str]) -> str | None:
    if construct in calls:
        return f"{construct}(x)"
    return SNIPPETS.get(construct)
