"""Python syntax POOP once refused and now runs as Python does."""

import re

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def test_a_walrus_binds_and_answers_the_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "(n := 10).print()\n(n + 1).print()\n"
    assert _printed(source, capsys) == "10\n11\n"


def test_a_walrus_in_a_block_binds_a_name_of_the_block(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "f = lambda x: (y := x * 2) + y\nf(3).print()\n"
    assert _printed(source, capsys) == "12\n"


def test_a_walrus_cannot_rebind_a_poop_name() -> None:
    with pytest.raises(ValidationError, match="POOP builtin name"):
        Interpreter().run_source("(Object := 5)")


_HOLDER = """
class Holder(Object):
    def __init__(self):
        self.x = 1
        self.__secret = 2

    def drop(self):
        del self.x, self.__secret
        return self.has_attr("x")

    @property
    def temp(self):
        return 20

    @temp.deleter
    def temp(self):
        "deleted".print()
"""


def test_del_removes_an_attribute_and_a_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _HOLDER + "h = Holder()\nh.drop().print()\na = 1\ndel a, h.temp\n"
    assert _printed(source, capsys) == "False\ndeleted\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        ("del Holder().nope", "Holder has no attribute 'nope' to remove"),
        ("del Holder().x\ndel Holder.nope", "Holder has no attribute 'nope' to remove"),
        (
            "del [1].append",
            "list is a value — it holds no state of its own; "
            "only an object of a class you defined can be given one",
        ),
        (
            "class Plain(Object):\n    @property\n    def p(self):\n        return 1\n"
            "del Plain().p",
            "Plain computes #p — it cannot be deleted",
        ),
        ("del str.upper", "str is a POOP builtin"),
        ("del Object.print", "#print is answered by every class"),
        (
            'Holder().del_attr("nope")',
            "Holder has no attribute 'nope' to remove",
        ),
    ],
    ids=[
        "absent",
        "absent-on-the-class",
        "a-value",
        "a-property",
        "a-builtin-class",
        "a-class-side-message",
        "del_attr-words-it-the-same",
    ],
)
def test_del_is_refused_in_poop_words(source: str, refusal: str) -> None:
    with pytest.raises(ExecutionError, match=re.escape(refusal)):
        Interpreter().run_source(_HOLDER + source)


def test_del_of_a_frozen_field_raises_the_dataclass_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "@dataclass(frozen=True)\nclass P:\n    x: int\n"
        "Try(lambda: P(1).del_attr('x')).except_(Dataclasses.FrozenInstanceError, "
        "lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == "cannot delete field 'x'\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('name = "ann"\nf"Hi {name}!".print()', "Hi ann!"),
        ('name = "ann"\nf"{name!r:>7}|".print()', "  'ann'|"),
        ('w = 6\nf"{3.14159:>{w}.2f}".print()', "  3.14"),
        ('x = 5\nf"{x=} {x * 2}".print()', "x=5 10"),
        ('f"{{literal}} {[1, 2]}".print()', "{literal} [1, 2]"),
        ('x = "a"\nf"{f\'<{x}>\'}".print()', "<a>"),
        ("f\"{'up'.upper()}\".class_().name().print()", "str"),
    ],
    ids=[
        "a-field",
        "conversion-and-spec",
        "nested-spec",
        "debug-and-expression",
        "braces-and-a-list",
        "nested-f-string",
        "answers-a-str",
    ],
)
def test_an_f_string_formats_as_in_python(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(source, capsys) == expected + "\n"


def test_an_f_string_field_runs_the_object_s_format(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Money(Object):\n"
        "    def __init__(self, cents):\n        self.cents = cents\n"
        '    def __str__(self):\n        return f"${self.cents / 100:.2f}"\n'
        'f"{Money(1250)} due".print()\n'
    )
    assert _printed(source, capsys) == "$12.50 due\n"


def test_a_t_string_is_still_refused() -> None:
    with pytest.raises(ValidationError, match="t-strings are forbidden"):
        Interpreter().run_source('t"{1}"')


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("x = 5\n(-x).print()", "-5"),
        ("x = 5\n(+x).print()", "5"),
        ("(-(-3)).print()", "3"),
        ("(+2.5).print()", "2.5"),
        ("(-True).print()", "-1"),
        ("(+True).print()", "1"),
        ("(-(1 + 2j)).print()", "(-1-2j)"),
        ("(+Fraction(1, 2)).print()", "1/2"),
        ("(-Decimal('1.5')).print()", "-1.5"),
        ("(+(1 + 2j)).print()", "(1+2j)"),
        ("(+Decimal('-0')).print()", "0"),
        ("(+Statistics.NormalDist(1, 2)).mean.print()", "1.0"),
        ("(-Statistics.NormalDist(1, 2)).mean.print()", "-1.0"),
        ("(+TimeDelta(days=1)).print()", "1 day, 0:00:00"),
        ("(-Counter(a=2, b=-1)).print()", "Counter({'b': 1})"),
        ("(+Counter(a=2, b=-1)).print()", "Counter({'a': 2})"),
        ("Operator.pos(-4).print()", "-4"),
    ],
    ids=[
        "minus-a-name",
        "plus-a-name",
        "minus-twice",
        "plus-a-float",
        "minus-a-bool",
        "plus-a-bool",
        "minus-a-complex",
        "plus-a-fraction",
        "minus-a-decimal",
        "plus-a-complex",
        "plus-a-decimal-applies-its-context",
        "plus-a-normal-dist",
        "minus-a-normal-dist",
        "plus-a-time-delta",
        "minus-a-counter",
        "plus-a-counter",
        "operator-pos",
    ],
)
def test_unary_minus_and_plus_are_sent_as_messages(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(source, capsys) == expected + "\n"


def test_a_class_with_neg_and_pos_answers_the_operators(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class V(Object):\n"
        "    def __init__(self, n):\n        self.n = n\n"
        "    def __neg__(self):\n        return V(self.n.negated())\n"
        "    def __pos__(self):\n        return self\n"
        '    def __str__(self):\n        return f"V({self.n})"\n'
        "(-V(4)).print()\n(+V(4)).print()\nV(2).negated().print()\n"
    )
    assert _printed(source, capsys) == "V(-4)\nV(4)\nV(-2)\n"


def test_a_class_s_own_negated_wins_over_its_neg(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class V(Object):\n"
        '    def __neg__(self):\n        return "slot"\n'
        '    def negated(self):\n        return "message"\n'
        "(-V()).print()\n"
    )
    assert _printed(source, capsys) == "message\n"


def test_unary_minus_on_a_value_without_it_is_not_understood() -> None:
    with pytest.raises(ExecutionError, match="does not understand #negated"):
        Interpreter().run_source('(-"text").print()')


_SEQUENCE = (
    "class Seq(Object):\n"
    "    def __init__(self, n):\n        self.n = n\n"
    "    def __iter__(self):\n        yield from range(self.n)\n"
    "    def evens(self):\n"
    "        yield 0\n        yield 2\n        return 'end'\n"
    "    def echo(self):\n"
    "        got = yield 'ready'\n        yield got\n"
    "    @staticmethod\n    def ones():\n        yield 1\n"
    "    @classmethod\n    def twos(cls):\n        yield 2\n"
    "    @property\n    def threes(self):\n        yield 3\n"
)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("list(Seq(3)).print()", "0 1 2"),
        ("list(Seq(3).iter().map(lambda x: x * 10)).print()", "0 10 20"),
        ("Seq(1).evens().class_().name().print()", "generator"),
        ("Seq(1).evens().print()", "<generator>"),
        ("g = Seq(1).evens()\ng.next().print()\ng.next().print()", "0\n2"),
        ("g = Seq(1).evens()\ng.has_next().print()\ng.next().print()", "True\n0"),
        ("list(Seq(1).evens().filter(lambda x: x > 0)).print()", "2"),
        ("Seq(1).evens().sum().print()", "2"),
        (
            "g = Seq(1).evens()\ng.next()\ng.next()\n"
            "Try(lambda: g.next()).except_(StopIteration, "
            "lambda e: e.value.print()).run()",
            "end",
        ),
        (
            "g = Seq(1).evens()\nlist(g)\n"
            "Try(lambda: g.next()).except_(StopIteration, "
            "lambda e: e.value.is_none().print()).run()",
            "True",
        ),
        ("g = Seq(1).echo()\ng.send(None).print()\ng.send(5).print()", "ready\n5"),
        ("g = Seq(1).echo()\ng.next()\ng.next().is_none().print()", "True"),
        ("Seq.ones().next().print()", "1"),
        ("Seq.twos().next().print()", "2"),
        ("Seq(1).threes.next().print()", "3"),
        ("(lambda n: (yield n * 2))(4).next().print()", "8"),
        ("g = Seq(1).evens()\ng.close().print()\ng.has_next().print()", "None\nFalse"),
    ],
    ids=[
        "an-iter-slot-that-yields",
        "the-iter-message",
        "answers-a-generator",
        "prints-as-a-generator",
        "next",
        "has-next-looks-ahead",
        "the-collection-protocol",
        "sum",
        "return-is-the-stop-value",
        "an-exhausted-walk-has-no-value",
        "send",
        "next-sends-none",
        "a-static-method",
        "a-class-method",
        "a-property",
        "a-block",
        "close",
    ],
)
def test_a_generator_runs_as_in_python(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(_SEQUENCE + source, capsys) == expected + "\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            "g = Seq(1).echo()\ng.has_next()\ng.send(1)",
            "generator holds a value #has_next looked ahead to — send #next for it before #send",
        ),
        (
            "g = Seq(1).echo()\ng.has_next()\ng.throw(ValueError('x'))",
            "send #next for it before #throw",
        ),
        (
            "Seq(1).echo().send(1)",
            "can't send non-None value to a just-started generator",
        ),
        ("g = Seq(1).echo()\ng.next()\ng.throw(ValueError('boom'))", "boom"),
    ],
    ids=["send-after-has-next", "throw-after-has-next", "send-first", "throw"],
)
def test_a_generator_refuses_as_python_does(source: str, refusal: str) -> None:
    with pytest.raises(ExecutionError, match=re.escape(refusal)):
        Interpreter().run_source(_SEQUENCE + source)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "g = Seq(1).evens()\ng.next()\ng.next()\n"
            "Try(lambda: g.send(None)).except_(StopIteration, "
            "lambda e: e.value.print()).run()",
            "end",
        ),
        (
            "g = Seq(1).echo()\ng.next()\ng.next()\n"
            "Try(lambda: g.send(None)).except_(StopIteration, "
            "lambda e: e.message().print()).run()",
            "generator is exhausted — send #next with a default, or ask #has_next",
        ),
    ],
    ids=["send-at-the-end", "send-past-the-end"],
)
def test_a_finished_generator_stops(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(_SEQUENCE + source, capsys) == expected + "\n"


def test_yield_from_in_an_async_method_is_refused() -> None:
    with pytest.raises(
        ValidationError, match="yield from in an async method is forbidden"
    ):
        Interpreter().run_source(
            "class A(Object):\n    async def m(self):\n        yield from [1]\n"
        )


def test_a_built_stop_iteration_answers_its_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "StopIteration(5).value.print()\nStopIteration().value.is_none().print()\n"
    assert _printed(source, capsys) == "5\nTrue\n"


def test_a_builtin_s_name_in_an_annotation_runs(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # `type` names a type here and reads no builtin, as in Python (ADR 289).
    source = (
        "class Shape:\n"
        "    pass\n"
        "class Factory:\n"
        "    kind: type = Shape\n"
        "    def build(self, kind: type[Shape]) -> Shape:\n"
        "        return kind()\n"
        "Factory().build(Shape).class_name().print()\n"
        "Factory.kind.name().print()\n"
    )
    assert _printed(source, capsys) == "Shape\nShape\n"
