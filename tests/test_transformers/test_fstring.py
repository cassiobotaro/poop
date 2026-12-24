from functools import partial

import pytest

from poop.interpreter import Interpreter
from poop.transformers.fstring import FstringTransformer
from tests._support import rewritten

_rewritten = partial(rewritten, FstringTransformer())


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('f"plain"', "'plain'.format()"),
        ('f"Hi {name}!"', "'Hi {}!'.format(name)"),
        # A field is formatted before the next is evaluated (ADR 299).
        ('f"{a} and {b}."', "'{} and '.format(a) + '{}.'.format(b)"),
        # A literal brace is doubled, so the template prints it once.
        ('f"{{x}} {y}"', "'{{x}} {}'.format(y)"),
        (
            'f"{x!r} {x!s} {x!a}"',
            "'{!r} '.format(x) + '{!s} '.format(x) + '{!a}'.format(x)",
        ),
        ('f"{x:>8}"', "'{:>8}'.format(x)"),
        # A nested spec is a text of its own, built after its field's value.
        (
            'f"{x!r:>{w}.{p}}"',
            "'{!r:{}}'.format(x, '>{}.'.format(w) + '{}'.format(p))",
        ),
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


def test_a_field_is_formatted_before_the_next_is_evaluated(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        """
xs = [1, 2, 3]
f"{xs} -> {xs.pop()} -> {xs}".print()
ys = [4, 5]
f"{ys!r:>{ys.pop()}}{ys}".print()
"""
    )
    assert capsys.readouterr().out == "[1, 2, 3] -> 3 -> [1, 2]\n  [4][4]\n"
