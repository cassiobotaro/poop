"""An in-place operator changes its receiver, as Python's does
(`doc/adr/0305-an-in-place-operator-changes-its-receiver.md`)."""

import pytest

from poop.interpreter import Interpreter


@pytest.mark.parametrize(
    ("made", "operator", "operand", "answer"),
    [
        ('bytearray(b"ab")', "+=", 'b"c"', "bytearray(b'abc')"),
        ('bytearray(b"ab")', "+=", 'memoryview(b"c")', "bytearray(b'abc')"),
        ('bytearray(b"ab")', "*=", "2", "bytearray(b'abab')"),
        ("deque([1])", "+=", "[2, 3]", "deque([1, 2, 3])"),
        ("deque([1])", "+=", "deque([2])", "deque([1, 2])"),
        ("deque([1], 2)", "+=", "range(5)", "deque([3, 4], maxlen=2)"),
        ('{"a": 1}', "|=", '[("b", 2)]', "{'a': 1, 'b': 2}"),
        ('{"a": 1}', "|=", 'ChainMap({"b": 2})', "{'a': 1, 'b': 2}"),
        ("OrderedDict(a=1)", "|=", '[("b", 2)]', "OrderedDict({'a': 1, 'b': 2})"),
        ('ChainMap({"a": 1})', "|=", '[("b", 2)]', "ChainMap({'a': 1, 'b': 2})"),
    ],
)
def test_an_alias_sees_the_change(
    made: str,
    operator: str,
    operand: str,
    answer: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "class C(Object):\n    def run(self):\n"
        f"        a = {made}\n        b = a\n        b {operator} {operand}\n"
        "        a.is_identical(b).print()\n        a.repr().print()\n\nC().run()"
    )
    assert capsys.readouterr().out == f"True\n{answer}\n"


@pytest.mark.parametrize(
    ("made", "operator"),
    [
        ('bytearray(b"a")', "+="),
        ("deque()", "+="),
        ("{}", "|="),
        ("ChainMap({})", "|="),
    ],
)
def test_an_operand_that_is_no_collection_is_refused(made: str, operator: str) -> None:
    with pytest.raises(Exception, match="does not understand #"):
        Interpreter().run_source(f"a = {made}\na {operator} 5")


def test_a_byte_array_repeated_by_no_count_is_refused() -> None:
    with pytest.raises(Exception, match="does not understand #"):
        Interpreter().run_source('a = bytearray(b"a")\na *= "b"')


def test_bytes_take_a_view(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source(
        '(b"a" + memoryview(b"b")).repr().print()\n'
        '(bytearray(b"a") + memoryview(b"b")).repr().print()'
    )
    assert capsys.readouterr().out == "b'ab'\nbytearray(b'ab')\n"
