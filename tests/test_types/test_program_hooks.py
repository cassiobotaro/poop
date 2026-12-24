"""What `copy` and a template hand a program's methods
(`doc/adr/0307-a-program-s-copy-and-template-hooks-are-handed-poop-values.md`)."""

import pytest

from poop.interpreter import Interpreter

_COPIED = """
class M(Object):
    def __init__(self, x):
        self.x = x
    def __deepcopy__(self, memo):
        made = M(Copy.deepcopy(self.x, memo))
        memo.at_put("k", made)
        return made
class St(Object):
    def __init__(self, x):
        self.x = x
        self.cache = 5
    def __getstate__(self):
        return {"x": self.x + 1}
class Se(Object):
    def __init__(self, x):
        self.x = x
    def __setstate__(self, state):
        self.x = (state.class_name(), state.at("x"))
class Rx(Object):
    def __init__(self, x):
        self.x = x
    def __reduce_ex__(self, protocol):
        return (Rx, (protocol + 1,), {"y": 7})
class Rl(Object):
    def __init__(self):
        self.xs = []
        self.d = {}
    def append(self, x):
        self.xs.append(x)
    def __setitem__(self, k, v):
        self.d.at_put(k, v)
    def __reduce__(self):
        return (Rl, (), None, [1, 2].iter(), {"a": 1}.items().iter())
class Tw(Object):
    def __init__(self):
        a = M([1])
        self.p = [a, a]
t = Copy.deepcopy(Tw())
m = {}
c = Copy.deepcopy([[1]], m)
"""

_FIELDS = """
class N(int):
    def __str__(self):
        return "N!"
class T(str):
    def __str__(self):
        return "T!"
class R(int):
    def __repr__(self):
        return "R!"
class Fm(int):
    def __format__(self, spec):
        return "<" + spec + ">"
class S(str, Enum):
    A = "a"
class I(int, Enum):
    A = 1
class P(Object):
    def __init__(self):
        self.name = "nome"
        self.kids = [1, 2]
        self.t = T("x")
    def __str__(self):
        return "P!"
class K(Object):
    def __getitem__(self, k):
        return (k, k.class_name())
"""


def _shown(setup: str, expression: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(f"{setup}\n[{expression}].repr().print()")
    return capsys.readouterr().out.removesuffix("]\n").removeprefix("[")


@pytest.mark.parametrize(
    ("expression", "answer"),
    [
        ("Copy.deepcopy(M([1])).x", "[1]"),
        ("t.p.at(0).is_identical(t.p.at(1))", "True"),
        ("Copy.copy(St(1)).x", "2"),
        ('Copy.copy(St(1)).has_attr("cache")', "False"),
        ("Copy.deepcopy(St(1)).x", "2"),
        ("Copy.copy(Se(1)).x", "('dict', 1)"),
        ("Copy.deepcopy(Se(1)).x", "('dict', 1)"),
        ("Copy.copy(Rx(1)).x", "5"),
        ("Copy.deepcopy(Rx(1)).y", "7"),
        ("Copy.copy(Rl()).xs", "[1, 2]"),
        ("Copy.copy(Rl()).d", "{'a': 1}"),
        ("m.len() > 0", "True"),
        ("c", "[[1]]"),
    ],
)
def test_the_hooks_copy_calls_are_handed_poop_values(
    expression: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _shown(_COPIED, expression, capsys) == answer


def test_a_state_of_attributes_and_slots(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
class Two(Object):
    def __init__(self):
        self.a = 1

    def __getstate__(self):
        return ({"a": 2}, None)

    def __setstate__(self, state):
        self.a = state

class Bare(Object):
    def __getstate__(self):
        return None

class Named(Object):
    def __reduce__(self):
        return "a name"

class Wrong(Object):
    def __reduce__(self):
        return 5
"""
    assert _shown(source, "Copy.copy(Two()).a", capsys) == "({'a': 2}, None)"
    assert _shown(source, "Copy.copy(Bare()).class_name()", capsys) == "'Bare'"
    assert _shown(source, "Copy.copy(Named()).class_name()", capsys) == "'Named'"
    with pytest.raises(Exception, match="TypeError"):
        Interpreter().run_source(f"{source}\nCopy.copy(Wrong())")


def test_a_memo_answers_as_a_dict(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
class Memo(Object):
    def __deepcopy__(self, memo):
        memo.at_put("a", 1)
        seen = [memo.at("a"), memo.len(), memo.includes("a"), list(memo)]
        memo.pop("a")
        return (seen, memo.len())
"""
    shown = _shown(source, "Copy.deepcopy(Memo())", capsys)
    assert shown == "([1, 1, True, ['a']], 0)"


def test_a_memo_of_another_kind_is_refused() -> None:
    with pytest.raises(Exception, match="#deepcopy's memo must be a dict, got an int"):
        Interpreter().run_source("Copy.deepcopy([], 5)")


@pytest.mark.parametrize(
    ("expression", "answer"),
    [
        ('f"{N(1)} {N(1):>4}"', "'N!    1'"),
        ("f\"{T('a')} {T('a'):>4}\"", "'T!    a'"),
        ('f"{Fm(1)} {Fm(1):x}"', "'<> <x>'"),
        ('f"{S.A} {S.A:>5}"', "'S.A   S.A'"),
        ('f"{I.A} {I.A:>5}"', "'I.A   I.A'"),
        ('"%s %s %s %d" % (N(1), T("a"), S.A, N(3))', "'N! T! S.A 3'"),
        ('"%x %05d %.1f" % (N(255), N(3), N(3))', "'ff 00003 3.0'"),
        ('"%s" % P()', "'P!'"),
        ('"{0.name} {0.name:>6} {0.kids[1]} {0.t}".format(P())', "'nome   nome 2 T!'"),
        ('"{0[a]} {0[1]}".format(K())', "\"('a', 'str') (1, 'int')\""),
        ('"%(a)s" % K()', "\"('a', 'str')\""),
        ('"{a}".format_map({"a": N(2)})', "'N!'"),
        ('"{0[a]:>5}".format({"a": 1})', "'    1'"),
        ('String.Formatter().format("{} {!s}", N(1), T("a"))', "'N! T!'"),
        ('"ab".translate({97: T("z")})', "'zb'"),
    ],
)
def test_a_template_formats_a_value_as_its_class_says(
    expression: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _shown(_FIELDS, expression, capsys) == answer


@pytest.mark.parametrize(
    "answered", ["5", "()", "(C,)", "(C, 5)", "(C, (), 1, 2, 3, 4, 5)"]
)
def test_a_reduction_of_another_shape_is_refused(answered: str) -> None:
    source = f"class C(Object):\n    def __reduce__(self):\n        return {answered}\n"
    with pytest.raises(Exception, match="must answer a tuple of two to six items"):
        Interpreter().run_source(f"{source}Copy.copy(C())")


def test_a_reduction_may_give_its_arguments_as_a_list(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        """
class C(Object):
    def __init__(self, x):
        self.x = x
    def __reduce__(self):
        return (C, [7])
Copy.copy(C(1)).x.print()
"""
    )
    assert capsys.readouterr().out == "7\n"


def test_a_template_reads_the_repr_and_the_items_a_program_changes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        """
class L(list):
    def __str__(self):
        return "L!"
class P(Object):
    def __repr__(self):
        return "P?"
"{0}|{0[1]}".format(L([7, 8])).print()
"{0!r}".format(P()).print()
"""
    )
    assert capsys.readouterr().out == "L!|8\nP?\n"


def test_a_template_item_of_what_has_none_is_refused() -> None:
    source = 'class P(Object):\n    def __repr__(self):\n        return "P?"\n'
    with pytest.raises(Exception, match="P does not understand #at"):
        Interpreter().run_source(source + '"{0[1]}".format(P())')
