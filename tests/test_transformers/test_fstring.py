from functools import partial

import pytest

from poop.transformers.fstring import FstringTransformer
from tests._support import rewritten

_rewritten = partial(rewritten, FstringTransformer())


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('f"plain"', "'plain'.format()"),
        ('f"Hi {name}!"', "'Hi {}!'.format(name)"),
        ('f"{a} and {b}"', "'{} and {}'.format(a, b)"),
        # A literal brace is doubled, so the template prints it once.
        ('f"{{x}} {y}"', "'{{x}} {}'.format(y)"),
        ('f"{x!r} {x!s} {x!a}"', "'{!r} {!s} {!a}'.format(x, x, x)"),
        ('f"{x:>8}"', "'{:>8}'.format(x)"),
        # A nested spec's value follows its own field's, the order `{}`
        # numbers in.
        ('f"{x!r:>{w}.{p}}"', "'{!r:>{}.{}}'.format(x, w, p)"),
        ('f"{x=}"', "'x={!r}'.format(x)"),
        ('f"{x * 2:.1f}"', "'{:.1f}'.format(x * 2)"),
        # An f-string inside a field is rewritten too.
        ("f\"{f'{x}'}\"", "'{}'.format('{}'.format(x))"),
    ],
    ids=[
        "no-field",
        "one-field",
        "two-fields",
        "doubled-braces",
        "conversions",
        "a-spec",
        "a-nested-spec",
        "a-debug-field",
        "an-expression",
        "a-nested-f-string",
    ],
)
def test_fstring_rewrite(source: str, expected: str) -> None:
    assert _rewritten(source) == expected


def test_a_t_string_is_left_for_its_validator() -> None:
    assert _rewritten('t"{x}"') == "t'{x}'"
