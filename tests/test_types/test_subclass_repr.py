"""A subclass of a builtin prints as Python's does
(`doc/adr/0311-a-subclass-of-a-builtin-prints-as-python-s-does.md`)."""

import pytest

from poop.interpreter import Interpreter

_CLASSES = """
class S(set):
    pass
class FS(frozenset):
    pass
class BA(bytearray):
    pass
class BY(bytes):
    pass
class De(deque):
    pass
class C(Counter):
    pass
class O(OrderedDict):
    pass
class DD(defaultdict):
    pass
class CM(ChainMap):
    pass
class F(Fraction):
    pass
class FD(frozendict):
    pass
class L(list):
    pass
class N(int):
    def __str__(self):
        return "N!"
class R(int):
    def __repr__(self):
        return "R!"
class Lr(list):
    def __repr__(self):
        return "Lr!"
class Tr(str):
    def __repr__(self):
        return "Tr!"
class Ts(str):
    def __str__(self):
        return "Ts!"
class Ds(dict):
    def __str__(self):
        return "Ds!"
class Dc(Decimal):
    def __repr__(self):
        return "Dc!"
class Fs(Fraction):
    def __str__(self):
        return "Fs!"
class Er(ValueError):
    def __repr__(self):
        return "Er!"
class Es(ValueError):
    def __str__(self):
        return "Es!"
P = namedtuple("P", "x y")
"""


@pytest.mark.parametrize(
    ("expression", "answer"),
    [
        ("S([1])", "S({1})"),
        ("S()", "S()"),
        ("FS([1])", "FS({1})"),
        ("FS()", "FS()"),
        ('BA(b"a")', "BA(b'a')"),
        ('BY(b"a")', "b'a'"),
        ("De([1], 2)", "De([1], maxlen=2)"),
        ("De([1])", "De([1])"),
        ('C("aab")', "C({'a': 2, 'b': 1})"),
        ("C()", "C()"),
        ('O({"a": 1})', "O({'a': 1})"),
        ("O()", "O()"),
        ('DD(None, {"a": 1})', "DD(None, {'a': 1})"),
        ('CM({"a": 1})', "CM({'a': 1})"),
        ("F(1, 2)", "F(1, 2)"),
        ('FD({"a": 1})', "FD({'a': 1})"),
        ("FD()", "FD()"),
        ("L([1])", "[1]"),
        # A `__str__` leaves the `repr`, and a `__repr__` changes the text of
        # a builtin that has no `__str__` in Python.
        ('(N(1), Ts("a"), Ds(), Fs(1, 2))', "(1, 'a', {}, Fs(1, 2))"),
        ('(R(1), Lr(), Tr("a"), Dc(1))', "(R!, Lr!, Tr!, Dc!)"),
        ('(str(N(1)), str(Ts("a")), str(Fs(1, 2)))', "('N!', 'Ts!', 'Fs!')"),
        ('(str(R(1)), str(Lr()), str(Tr("a")))', "('R!', 'Lr!', 'a')"),
        ('(str(Dc(1)), str(Er("x")), str(Es("x")))', "('1', 'x', 'Es!')"),
        # A constructor converts a subclass to the builtin itself.
        ("tuple(P(1, 2))", "(1, 2)"),
        ("frozenset(FS([1]))", "frozenset({1})"),
        ("int(N(1)).class_name()", "'int'"),
        ('str(Ts("a")).class_name()', "'str'"),
        ('bytes(BY(b"a")).class_name()', "'bytes'"),
        ("float(Fl(1.5)).class_name()", "'float'"),
        ("complex(Co(1)).class_name()", "'complex'"),
    ],
)
def test_a_subclass_prints_as_pythons(
    expression: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(
        f"{_CLASSES}\nclass Fl(float):\n    pass\n\nclass Co(complex):\n    pass\n\n"
        f"[{expression}].repr().print()"
    )
    assert capsys.readouterr().out == f"[{answer}]\n"


def test_a_repr_a_base_wrote_stands(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source("""
class A(int):
    def __repr__(self):
        return "A!"

class B(A):
    def __str__(self):
        return "B!"

[B(1)].repr().print()
B(1).print()
""")
    assert capsys.readouterr().out == "[A!]\nB!\n"
