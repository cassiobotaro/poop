"""`int`, `float`, `complex` and `bytes` ask a program's class (ADR 331)."""

import pytest

from poop import Interpreter
from poop.errors import ExecutionError
from poop.types.int import Int

_CLASSES = """
class A:
    def __int__(self): return 3
    def __float__(self): return 1.5
    def __complex__(self): return 1j
    def __bytes__(self): return b"q"
class P(A):
    pass
class I:
    def __index__(self): return 2
class F:
    def __float__(self): return 2.25
class T:
    def __int__(self): return True
class N(int):
    def __int__(self): return 9
    def __float__(self): return 9.5
class M(int):
    def __index__(self): return 9
class G(float):
    def __float__(self): return 9.5
class Z(float):
    def __complex__(self): return 9j
class D(Decimal):
    def __float__(self): return 9.5
class S(str):
    def __int__(self): return 7
    def __bytes__(self): return b"s"
    def __complex__(self): return 7j
class L(list):
    def __bytes__(self): return b"l"
class B:
    def __int__(self): return "x"
    def __float__(self): return 1
    def __complex__(self): return 1.0
    def __bytes__(self): return "x"
class R:
    def __int__(self): return ValueError.raise_("mine")
class W(complex):
    def __complex__(self): return 9j
class C:
    pass
"""


@pytest.mark.parametrize(
    ("expression", "printed"),
    [
        ("int(A())", "3"),
        ("int(P())", "3"),
        ("int(I())", "2"),
        ("int(T())", "1"),
        ("int(N(1))", "9"),
        # `int` holds the `__int__` that Python asks first.
        ("int(M(1))", "1"),
        ('int(S("1"))', "7"),
        ('int(S("11"), 2)', "3"),
        ("float(A())", "1.5"),
        ("float(I())", "2.0"),
        ("float(N(1))", "9.5"),
        ("float(M(1))", "1.0"),
        ("float(G(1))", "9.5"),
        ("float.from_number(F())", "2.25"),
        ("float.from_number(I())", "2.0"),
        ("float.from_number(G(1))", "1.0"),
        ('float.from_number(Decimal("1.5"))', "1.5"),
        ("complex(A())", "1j"),
        ("complex(F())", "(2.25+0j)"),
        ("complex(I())", "(2+0j)"),
        ("complex(1, F())", "(1+2.25j)"),
        ("complex(A(), 1)", "2j"),
        ("complex(F(), True)", "(2.25+1j)"),
        ('complex(Decimal("2"))', "(2+0j)"),
        ("complex(Fraction(1, 2), Decimal(3))", "(0.5+3j)"),
        ("complex(G(1))", "(1+0j)"),
        ("complex(Z(1))", "9j"),
        ("complex(D(1))", "(1+0j)"),
        # A text is parsed before its class is asked.
        ('complex(S("1"))', "(1+0j)"),
        ("complex.from_number(A())", "1j"),
        ("complex.from_number(F())", "(2.25+0j)"),
        ("bytes(A())", "b'q'"),
        ('bytes(S("1"))', "b's'"),
        ("bytes(L([1]))", "b'l'"),
        ('bytes(S("é"), "latin-1")', "b'\\xe9'"),
        ("bytes(I())", "b'\\x00\\x00'"),
        ("bytearray(L([1]))", "bytearray(b'\\x01')"),
    ],
)
def test_a_class_says_how_it_converts(
    expression: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(f"{_CLASSES}\n{expression}.print()\n")
    assert capsys.readouterr().out == f"{printed}\n"


@pytest.mark.parametrize(
    ("expression", "refusal"),
    [
        ("int(B())", "TypeError: B's int value must be an int, got a str"),
        ("float(B())", "TypeError: B's float value must be a float, got an int"),
        (
            "complex(B())",
            "TypeError: B's complex value must be a complex, got a float",
        ),
        ("bytes(B())", "TypeError: B's bytes value must be a bytes, got a str"),
        ("int(R())", "ValueError: mine"),
        ("int(F())", "TypeError: cannot convert F to int"),
        ("float(C())", "TypeError: cannot convert C to float"),
        ("complex(C())", "TypeError: cannot convert C to complex"),
        ("bytearray(A())", "TypeError: cannot convert A to bytearray"),
        (
            "complex(1, C())",
            "TypeError: complex's imaginary part must be int or float, got a C",
        ),
        (
            "complex(1, W(1))",
            "TypeError: complex's imaginary part must be int or float, got a W",
        ),
        (
            "float.from_number(C())",
            "TypeError: #from_number expects a real number, got a C",
        ),
    ],
)
def test_a_refusal_names_the_role(expression: str, refusal: str) -> None:
    with pytest.raises(ExecutionError) as caught:
        Interpreter().run_source(f"{_CLASSES}\n{expression}\n")
    assert refusal in str(caught.value)


def test_an_int_holds_the_float_slot_as_python_s_does() -> None:
    # What makes `class M(int)` with only an `__index__` convert by its value.
    assert float(Int(3)) == 3.0
