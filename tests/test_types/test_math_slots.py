"""`Math` and `Cmath` ask a program's class for its number (ADR 331)."""

import pytest

from poop import Interpreter
from poop.errors import ExecutionError

_CLASSES = """
class F:
    def __float__(self): return 2.25
class I:
    def __index__(self): return 4
class Z:
    def __complex__(self): return -1+0j
class N(int):
    def __float__(self): return 9.5
class G(float):
    def __float__(self): return 9.5
class D(Decimal):
    def __float__(self): return 9.5
class W(complex):
    def __complex__(self): return 9j
class C:
    pass
"""


@pytest.mark.parametrize(
    ("expression", "printed"),
    [
        ("Math.sqrt(F())", "1.5"),
        ("Math.sqrt(I())", "2.0"),
        ("Math.floor(F())", "2"),
        ("Math.ceil(F())", "3"),
        ("Math.fsum([F(), F()])", "4.5"),
        ("Math.log2(I())", "2.0"),
        ("Math.log(I(), 2)", "2.0"),
        ("Math.pow(N(4), 1)", "9.5"),
        # Python reads these as they are.
        ("Math.floor(N(4))", "4"),
        ("Math.log2(N(4))", "2.0"),
        ("Math.log10(N(100))", "2.0"),
        ("Math.log(N(4), 2)", "2.0"),
        ("Math.trunc(N(4))", "4"),
        ("Math.sqrt(G(4))", "2.0"),
        ("Cmath.sqrt(Z())", "1j"),
        ("Cmath.sqrt(F())", "(1.5+0j)"),
        ("Cmath.sqrt(I())", "(2+0j)"),
        ("Cmath.sqrt(D(4))", "(2+0j)"),
        ("Cmath.sqrt(W(4))", "(2+0j)"),
        ("Cmath.rect(F(), 0)", "(2.25+0j)"),
    ],
)
def test_a_class_says_its_number(
    expression: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(f"{_CLASSES}\n{expression}.print()\n")
    assert capsys.readouterr().out == f"{printed}\n"


@pytest.mark.parametrize(
    ("expression", "sentence"),
    [
        ("Math.sqrt(C())", "#sqrt expects a real number, got a C"),
        ("Math.sqrt(Z())", "#sqrt expects a real number, got a Z"),
        # Python asks `trunc` and `sumprod` for no `__float__`.
        ("Math.trunc(F())", "#trunc expects a real number, got a F"),
        ("Math.sumprod([F()], [2])", "#sumprod expects a real number, got a F"),
        ("Cmath.sqrt(C())", "#sqrt expects a number, got a C"),
    ],
)
def test_a_class_with_no_number_is_refused(expression: str, sentence: str) -> None:
    with pytest.raises(ExecutionError) as caught:
        Interpreter().run_source(f"{_CLASSES}\n{expression}\n")
    assert sentence in str(caught.value)


@pytest.mark.parametrize("base", ["object", "float", "int"])
def test_a_class_rounds_its_own_way(
    base: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
class R({base}):
    def __floor__(self):
        return "down"

    def __ceil__(self):
        return "up"

    def __trunc__(self):
        return "in"

"{{}} {{}} {{}}".format(Math.floor(R()), Math.ceil(R()), Math.trunc(R())).print()
"""
    Interpreter().run_source(source)
    assert capsys.readouterr().out == "down up in\n"
