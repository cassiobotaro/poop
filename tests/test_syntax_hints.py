"""POOP's hint on a syntax error, and the errors it must leave alone.

A hint is read off CPython's own report: its sentence, the offending line and
the offset into it. So the two lists below are the whole contract. `_HINTED`
holds the mistakes POOP itself invites, each with the sentence a reader gets;
`_UNHINTED` holds programs that fail to parse for any other reason and must
read as CPython wrote them — among them the near misses, where a hint would
appear where it does not belong
(`doc/adr/0086-a-syntax-error-is-hinted-from-cpython-s-own-report.md`).

The pins run the real parser. CPython can reword a sentence under the
detection; a hint then disappears in silence, and a pin fails instead.
"""

import ast

import pytest

from poop.errors import ParseError
from poop.interpreter import Interpreter
from poop.parser import parse
from poop.syntax_hints import hinted

_IN_PARENTHESES = "invalid decimal literal — a number takes a message in parentheses: "

_NOT_ASSIGNED = "cannot assign to the answer of a message — "
_AT_PUT = "to change an element, write obj.at_put(key, value)"
_A_NAME = "assign to a name, or send a message that changes the object"

_HINTED: list[tuple[str, str]] = [
    # --- a message sent to a number literal ---
    ("1.print()", _IN_PARENTHESES + "(1).print(…)"),
    ("x = 5.abs()", _IN_PARENTHESES + "(5).abs(…)"),
    ("10.times()", _IN_PARENTHESES + "(10).times(…)"),
    ("1_000.print()", _IN_PARENTHESES + "(1_000).print(…)"),
    # A minus is the literal's own after an operator or at the start...
    ("-1.abs()", _IN_PARENTHESES + "(-1).abs(…)"),
    ("x = -1.abs()", _IN_PARENTHESES + "(-1).abs(…)"),
    ("x = 2 ** -1.abs()", _IN_PARENTHESES + "(-1).abs(…)"),
    ("xs.do(lambda x: -1.abs())", _IN_PARENTHESES + "(-1).abs(…)"),
    ("x = y if -1.abs() else z", _IN_PARENTHESES + "(-1).abs(…)"),
    # ...and a subtraction's after a value, however it is spaced.
    ("y = a - 1.abs()", _IN_PARENTHESES + "(1).abs(…)"),
    ("y = a-1.abs()", _IN_PARENTHESES + "(1).abs(…)"),
    ("y = a -1.abs()", _IN_PARENTHESES + "(1).abs(…)"),
    ("y = f(a) - 1.abs()", _IN_PARENTHESES + "(1).abs(…)"),
    # --- print and exec written as statements ---
    ('print "hi"', "print() is forbidden — use obj.print() instead"),
    ("print x", "print() is forbidden — use obj.print() instead"),
    ('exec "x"', "exec() is forbidden — metaprogramming is not allowed"),
    # --- an assignment to the answer of a message ---
    ("x.at(0) = 3", _NOT_ASSIGNED + _AT_PUT),
    ('d.at("k") = 1', _NOT_ASSIGNED + _AT_PUT),
    ("x.at(0) += 1", _NOT_ASSIGNED + _AT_PUT),
    ('d.at("=)") = 1', _NOT_ASSIGNED + _AT_PUT),
    ("x.at(a == b) >>= 1", _NOT_ASSIGNED + _AT_PUT),
    ("x.at(f(1), [2]) = 3", _NOT_ASSIGNED + _AT_PUT),
    # `at_put` is named only when `at` is the message whose answer is assigned.
    ("x.y.at(0).z() = 1", _NOT_ASSIGNED + _A_NAME),
    ("x.format(y.at(0)) = 1", _NOT_ASSIGNED + _A_NAME),
    ("x.len() = 3", _NOT_ASSIGNED + _A_NAME),
    ("f() = 1", _NOT_ASSIGNED + _A_NAME),
    ("x.len() -= 1", _NOT_ASSIGNED + _A_NAME),
]

_UNHINTED: list[str] = [
    # Other literals CPython refuses.
    "x = 1abc",
    "1_",
    "0b12",
    "1.2.3",
    "x = 0777",
    # An assignment CPython refuses that is no assignment to a message.
    "x.at(0), y = 1, 2",
    "del x.at(0)",
    "for x.at(0) in y: pass",
    # An assignment inside a call that is no block.
    "f(x.y = 1)",
    "f(a = 1 +)",
    # A block before the error that the error is not in.
    "f(lambda: 1, x += 1)",
    "f(lambda: 1, return 2)",
    # Two expressions in one block: CPython cannot tell it from a missing comma.
    "c.if_true(lambda: a.print() b.print())",
    "xs.do(lambda x:\n    x.print()\n    x.print())",
    "x = lambda: 1 +",
    # Smalltalk habits: two names in a row is also what a typing mistake is.
    "x := 1",
    "x print",
    "x at: 0",
    "[1 2 3]",
    # The rest of the inventory.
    "x = not",
    "x = 1 if y",
    "if x",
    "x = 1 +",
    "x = (1",
    'x = "abc',
    "class A:\npass",
    "  x = 1",
    "f(a b)",
    "a = 1 2",
    "return = 1",
    "x = y return",
    "pass pass",
]


def _cpython(source: str) -> SyntaxError:
    with pytest.raises(SyntaxError) as info:
        ast.parse(source)
    return info.value


def _message(source: str) -> str:
    with pytest.raises(ParseError) as info:
        Interpreter().transform_source(source)
    return info.value.message


def test_a_number_then_a_name_is_still_what_cpython_reports() -> None:
    error = _cpython("1.print()")
    assert (error.msg, error.offset, error.text) == (
        "invalid decimal literal",
        2,
        "1.print()",
    )


@pytest.mark.parametrize(("source", "sentence"), _HINTED)
def test_a_mistake_poop_invites_is_hinted(source: str, sentence: str) -> None:
    assert _message(source) == sentence


@pytest.mark.parametrize("source", _UNHINTED)
def test_any_other_syntax_error_reads_as_cpython_wrote_it(source: str) -> None:
    assert _message(source) == _cpython(source).msg


def test_a_syntax_error_with_no_quoted_line_is_not_hinted() -> None:
    # CPython leaves `text` empty for some failures, and there is then no
    # line to read the mistake off.
    assert hinted(SyntaxError("invalid decimal literal", ("f", 1, 2, None))) is None


# --- print and exec written as statements ---


@pytest.mark.parametrize("name", ["print", "exec"])
def test_a_legacy_statement_is_still_what_cpython_reports(name: str) -> None:
    assert _cpython(f'{name} "x"').msg == (
        f"Missing parentheses in call to '{name}'. Did you mean {name}(...)?"
    )


def test_a_legacy_statement_with_no_validator_to_quote_keeps_cpythons_sentence() -> (
    None
):
    # The hint is the validator's own sentence; with the validator gone
    # there is nothing to quote, and nothing is invented.
    source = 'print "hi"'
    with pytest.raises(ParseError) as info:
        Interpreter(validators=[]).transform_source(source)
    assert info.value.message == _cpython(source).msg


def test_parse_without_an_explanation_keeps_cpythons_sentence() -> None:
    source = 'print "hi"'
    with pytest.raises(ParseError) as info:
        parse(source)
    assert info.value.message == _cpython(source).msg


# --- an assignment to the answer of a message ---


def test_an_assignment_to_a_call_is_still_what_cpython_reports() -> None:
    plain = _cpython("x.at(0) = 3")
    assert (plain.msg, plain.offset) == (
        "cannot assign to function call here. Maybe you meant '==' instead of '='?",
        1,
    )
    augmented = _cpython("x.at(0) += 1")
    assert (augmented.msg, augmented.offset) == (
        "'function call' is an illegal expression for augmented assignment",
        1,
    )


def test_a_report_whose_line_shows_no_call_gets_the_general_remedy() -> None:
    # The sentence is CPython's word that a call was assigned to; a line that
    # does not show one, however it was quoted, names no message.
    report = SyntaxError(
        "'function call' is an illegal expression for augmented assignment",
        ("f", 1, 1, "x += 1\n"),
    )
    assert hinted(report) == _NOT_ASSIGNED + _A_NAME
