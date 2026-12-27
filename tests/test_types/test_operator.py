import operator

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.operator_ import Operator


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_operator_mirrors_every_name_of_the_operator_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    # `is_none` and `not_` live on the metaclass, ahead of the class side's own.
    mirrored = {name for name in vars(Operator) if is_message(name)}
    mirrored |= {"is_none", "not_"}
    assert mirrored == set(operator.__all__)


def test_operator_is_named_operator(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Operator.name().print()", capsys) == "Operator\n"


def test_operator_has_no_instances() -> None:
    assert (
        "TypeError: Operator has no instances — send its functions to the "
        "class, as in Operator.add(1, 2)"
    ) in _refusal("Operator()")


def test_operator_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Operator = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Operator.add(1, 2)", "3"),
        ("Operator.sub(5, 2)", "3"),
        ("Operator.mul(2, 3)", "6"),
        ("Operator.truediv(3, 2)", "1.5"),
        ("Operator.floordiv(7, 2)", "3"),
        ("Operator.mod(7, 2)", "1"),
        ("Operator.pow(2, 10)", "1024"),
        ("Operator.lshift(1, 3)", "8"),
        ("Operator.rshift(8, 3)", "1"),
        ("Operator.and_(6, 3)", "2"),
        ("Operator.or_(6, 3)", "7"),
        ("Operator.xor(6, 3)", "5"),
        ("Operator.lt(1, 2)", "True"),
        ("Operator.le(2, 2)", "True"),
        ("Operator.eq(1, 2)", "False"),
        ("Operator.ne(1, 2)", "True"),
        ("Operator.ge(1, 2)", "False"),
        ("Operator.gt(2, 1)", "True"),
        ("Operator.add(1, 2).class_name()", "int"),
        ("Operator.lt(1, 2).class_name()", "bool"),
        ("Operator.concat([1], [2])", "1 2"),
        ("Operator.concat('a', 'b')", "ab"),
        ("Operator.neg(3)", "-3"),
        ("Operator.pos(-3)", "-3"),
        ("Operator.pos(True)", "1"),
        ("Operator.abs(-3)", "3"),
        ("Operator.invert(5)", "-6"),
        ("Operator.inv(5)", "-6"),
        ("Operator.not_(0)", "True"),
        ("Operator.truth([])", "False"),
        ("Operator.truth([1])", "True"),
        ("Operator.is_(None, None)", "True"),
        ("Operator.is_not(None, None)", "False"),
        ("Operator.is_none(None)", "True"),
        ("Operator.is_none(1)", "False"),
        ("Operator.is_not_none(1)", "True"),
        ("Operator.contains([1, 2], 2)", "True"),
        ("Operator.contains('abc', 'z')", "False"),
        ("Operator.getitem([1, 2], 1)", "2"),
        ("Operator.getitem({'a': 1}, 'a')", "1"),
        ("Operator.index(3)", "3"),
        ("Operator.index(True).class_name()", "int"),
        ("Operator.countOf([1, 2, 1], 1)", "2"),
        ("Operator.indexOf([1, 2, 1], 2)", "1"),
        ("Operator.length_hint([1, 2])", "2"),
        ("Operator.length_hint(5, 7)", "7"),
        ("Operator.call(lambda a, b: a + b, 1, 2)", "3"),
        ("Operator.iadd(1, 2)", "3"),
        ("Operator.isub(3, 2)", "1"),
        ("Operator.imul(2, 3)", "6"),
        ("Operator.itruediv(3, 2)", "1.5"),
        ("Operator.ifloordiv(7, 2)", "3"),
        ("Operator.imod(7, 2)", "1"),
        ("Operator.ipow(2, 3)", "8"),
        ("Operator.ilshift(1, 1)", "2"),
        ("Operator.irshift(4, 1)", "2"),
        ("Operator.iand(6, 3)", "2"),
        ("Operator.ior(6, 3)", "7"),
        ("Operator.ixor(6, 3)", "5"),
        ("Operator.iconcat('a', 'b')", "ab"),
        ("Operator.add", "<block>"),
    ],
)
def test_each_function_answers_what_its_operator_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{printed}\n"


def test_iadd_extends_the_programs_own_list(capsys: pytest.CaptureFixture[str]) -> None:
    source = "xs = [1]\nOperator.iadd(xs, [2])\nOperator.iconcat(xs, [3])\nxs.print()"
    assert _printed(source, capsys) == "1 2 3\n"


def test_setitem_and_delitem_change_the_collection(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "xs = [1, 2, 3]\n"
        "Operator.setitem(xs, 0, 9).print()\n"
        "Operator.delitem(xs, 1).print()\n"
        "xs.print()"
    )
    assert _printed(source, capsys) == "None\nNone\n9 3\n"


def test_a_function_is_a_block_a_message_takes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed("[1, 2, 3].reduce(0, Operator.add).print()", capsys) == "6\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Operator.itemgetter(1)([5, 6])", "6"),
        ("Operator.itemgetter(0, 2)('abc')", "a c"),
        ("Operator.itemgetter('k')({'k': 1})", "1"),
        ("Operator.methodcaller('replace', 'a', 'b')('aa')", "bb"),
        ("Operator.methodcaller('split', sep=',')('a,b')", "a b"),
        ("Operator.attrgetter('upper')('a')()", "A"),
        ("Operator.itemgetter(1)", "operator.itemgetter(1)"),
        ("Operator.attrgetter('x')", "operator.attrgetter('x')"),
        ("Operator.methodcaller('x')", "operator.methodcaller('x')"),
        ("Operator.itemgetter(1).class_name()", "itemgetter"),
        ("Operator.itemgetter.name()", "itemgetter"),
    ],
)
def test_the_getters_read_what_they_were_built_with(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{printed}\n"


def test_a_getter_is_a_key(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "[('b', 2), ('a', 1)].sorted(key=Operator.itemgetter(1)).print()\n"
        "['bb', 'a'].sorted(key=Operator.methodcaller('len')).print()"
    )
    assert _printed(source, capsys) == "('a', 1) ('b', 2)\na bb\n"


def test_attrgetter_follows_a_dotted_path(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class Point(Object):\n"
        "    def __init__(self, x):\n"
        "        self.x = x\n"
        "class Box(Object):\n"
        "    def __init__(self, p):\n"
        "        self.p = p\n"
        "Operator.attrgetter('p.x')(Box(Point(3))).print()\n"
        "Operator.attrgetter('p', 'p.x')(Box(Point(4))).at(1).print()"
    )
    assert _printed(source, capsys) == "3\n4\n"


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ("Operator.concat(1, 2)", "TypeError: #concat expects a sequence, got an int"),
        (
            "Operator.iconcat(1, 2)",
            "TypeError: #iconcat expects a sequence, got an int",
        ),
        ("Operator.pos('a')", "str does not understand #positive"),
        ("Operator.index(1.5)", "TypeError: #index expects an int, got a float"),
        ("Operator.neg([1])", "list does not understand #negated"),
        ("Operator.getitem(1, 0)", "int does not understand #at"),
        (
            "Operator.countOf(1, 1)",
            "TypeError: #countOf expects a collection, got an int",
        ),
        (
            "Operator.indexOf([1], 2)",
            "ValueError: indexOf: the value is not in the collection",
        ),
        (
            "Operator.length_hint([], 'a')",
            "TypeError: #length_hint's default must be an int, got a str",
        ),
        ("Operator.call(1)", "TypeError: #call expects a block"),
        ("Operator.add(1, 'a')", "TypeError: int does not understand #+ with a str"),
        (
            "Operator.attrgetter(1)",
            "TypeError: #attrgetter expects a str, got an int",
        ),
        (
            "Operator.methodcaller(1)",
            "TypeError: #methodcaller expects a str, got an int",
        ),
        (
            "Operator.itemgetter(1)(1, 2)",
            "TypeError: itemgetter expected 1 argument, got 2",
        ),
        (
            "Operator.attrgetter('x')(a=1)",
            "TypeError: attrgetter takes no keyword arguments",
        ),
        ("Operator.attrgetter('_x')(1)", "_x is private"),
        ("Operator.methodcaller('_x')(1)", "_x is private"),
    ],
)
def test_a_wrong_argument_is_refused_in_poops_words(send: str, refusal: str) -> None:
    assert refusal in _refusal(send)


def test_matmul_and_imatmul_send_the_programs_own_at_operator(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Grid(Object):\n"
        "    def __matmul__(self, other):\n"
        "        return other * 10\n"
        "Operator.matmul(Grid(), 4).print()\n"
        "Operator.imatmul(Grid(), 5).print()\n"
    )
    assert _printed(source, capsys) == "40\n50\n"


def test_matmul_refuses_what_has_no_at_operator() -> None:
    assert "TypeError: int does not understand #@ with an int" in _refusal(
        "Operator.matmul(1, 2)"
    )


def test_length_hint_raises_a_negative_length_as_a_value_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Broken(Object):\n"
        "    def __len__(self):\n"
        "        return -1\n"
        "Try(lambda: Operator.length_hint(Broken()))"
        ".except_(ValueError, lambda e: e.print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "ValueError: Broken's length must not be negative, got -1\n"
    )


def test_length_hint_keeps_the_programs_own_value_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Endless(Object):\n"
        "    def __len__(self):\n"
        "        ValueError.raise_('no end in sight')\n"
        "Try(lambda: Operator.length_hint(Endless()))"
        ".except_(ValueError, lambda e: e.print()).run()\n"
    )
    assert _printed(source, capsys) == "ValueError: no end in sight\n"


@pytest.mark.parametrize(
    ("body", "printed"),
    [
        ("return 5", "5"),
        ("TypeError.raise_('mine')", "7"),
    ],
    ids=["an-int", "a-type-error-it-raises-answers-the-default"],
)
def test_length_hint_reads_a_programs_hint(
    body: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        "class Hinted(Object):\n"
        "    def __length_hint__(self):\n"
        f"        {body}\n"
        "Operator.length_hint(Hinted(), 7).print()\n"
    )
    assert _printed(source, capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("answer", "refusal"),
    [
        ('"x"', "TypeError: Hinted's length hint must be an int, got a str"),
        ("-1", "ValueError: Hinted's length hint must not be negative, got -1"),
    ],
    ids=["a-str", "a-negative-int"],
)
def test_length_hint_refuses_a_hint_that_is_not_a_length(
    answer: str, refusal: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        "class Hinted(Object):\n"
        "    def __length_hint__(self):\n"
        f"        return {answer}\n"
        "Try(lambda: Operator.length_hint(Hinted()))"
        ".except_(Exception, lambda e: e.print()).run()\n"
    )
    assert _printed(source, capsys) == f"{refusal}\n"
