"""POOP's hint on a syntax error, and the errors it must leave alone.

A hint is read off CPython's own report: its sentence, the offending line and
the offset into it. So the two lists below are the whole contract. `_HINTED`
holds the mistakes POOP itself invites and the spellings a reader brings from
Smalltalk, each with the sentence a reader gets;
`_UNHINTED` holds programs that fail to parse for any other reason and must
read as CPython wrote them — among them the near misses, where a hint would
appear where it does not belong
(`doc/adr/0086-a-syntax-error-is-hinted-from-cpython-s-own-report.md`). The
one hint that guesses, a message written without its dot, has the slips it
also answers in `_HINTED` and the ones it must not in `_UNHINTED`
(`doc/adr/0087-a-smalltalk-spelling-is-hinted-and-a-guess-says-if.md`).
Inside brackets the same guess follows CPython's question about a comma, and
the missing commas it also answers are in `_HINTED` too
(`doc/adr/0089-a-message-with-no-dot-is-hinted-inside-brackets-after-cpython-s-sentence.md`).

The pins run the real parser. CPython can reword a sentence under the
detection; a hint then disappears in silence, and a pin fails instead.
"""

import ast

import pytest

from poop.errors import ParseError
from poop.explain import SNIPPETS
from poop.interpreter import Interpreter
from poop.parser import parse
from poop.syntax_hints import FORBIDDEN_STATEMENTS, hinted
from poop.types._selectors import SMALLTALK_SELECTORS

_IN_PARENTHESES = "invalid decimal literal — a number takes a message in parentheses: "

_NOT_ASSIGNED = "cannot assign to the answer of a message — "
_AT_PUT = "to change an element, write obj.at_put(key, value)"
_A_NAME = "assign to a name, or send a message that changes the object"

_ONE_EXPRESSION = "a block holds one expression, not a statement; "
_DROP_RETURN = "a block answers its expression — drop the return"
_CANNOT_ASSIGN = (
    "it cannot assign — send a message that changes an object, "
    "such as obj.set_attr(name, value)"
)

_WITH_EQUALS = " — an assignment is written with =, not :="
_WITH_RETURN = "invalid syntax — a method answers with return, not ^"
_DROP_CARET = "a block answers its expression — drop the ^"
_A_LAMBDA = "invalid syntax — a block is written lambda "
_A_STRING_OF_ONE = "invalid syntax — a character is a string of one: "
_DROP_PERIOD = "invalid syntax — a statement ends with its line; drop the period"


def _a_message(selector: str, spelling: str) -> str:
    """The conditional hint for `selector` written with no dot."""
    return f"invalid syntax — if {selector} is a message, write {spelling}"


_A_COMMA = "invalid syntax. Perhaps you forgot a comma?"


def _or_a_message(selector: str, spelling: str) -> str:
    """The hint for `selector` with no dot where CPython asks about a comma."""
    return f"{_A_COMMA} — or, if {selector} is a message, write {spelling}"


def _quoting(topic: str) -> str:
    """The block sentence that ends in the validators' own for `topic`."""
    return _ONE_EXPRESSION + Interpreter().explain(topic)[0]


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
    # --- a statement inside a block ---
    ("f = lambda: return 1", _ONE_EXPRESSION + _DROP_RETURN),
    ("f = lambda:return 1", _ONE_EXPRESSION + _DROP_RETURN),
    ("xs.do(lambda x: return x)", _ONE_EXPRESSION + _DROP_RETURN),
    ("f = lambda x, y=1: return x", _ONE_EXPRESSION + _DROP_RETURN),
    ("g = lambda: lambda: return 1", _ONE_EXPRESSION + _DROP_RETURN),
    ("d = {1: lambda: return 2}", _ONE_EXPRESSION + _DROP_RETURN),
    ("c.if_true_if_false(lambda: return 1, lambda: 2)", _ONE_EXPRESSION + _DROP_RETURN),
    ("f = lambda: pass", _ONE_EXPRESSION + "a block that does nothing is lambda: None"),
    (
        "f = lambda *a, **k: pass",
        _ONE_EXPRESSION + "a block that does nothing is lambda: None",
    ),
    # A statement a validator forbids answers that validator's sentence.
    (
        "f = lambda: raise ValueError",
        _ONE_EXPRESSION + "raise is forbidden — use ExcType.raise_('msg') instead",
    ),
    (
        "f = lambda: assert x",
        _ONE_EXPRESSION + "assert is forbidden — use obj.assert_('message') instead",
    ),
    (
        "f = lambda: for i in y: 1",
        _ONE_EXPRESSION + "for loops are forbidden — use col.do(block) instead",
    ),
    ("f = lambda: import os", _quoting("import")),
    ("f = lambda: if x: 1", _quoting("if")),
    ("f = lambda: while x: 1", _quoting("while")),
    (
        "f = lambda x: yield x",
        _ONE_EXPRESSION + "it yields in parentheses, as in lambda x: (yield x)",
    ),
    ("f = lambda: try: 1", _quoting("try")),
    ("f = lambda: with x: 1", _quoting("with")),
    ("f = lambda: global x", _quoting("global")),
    # A statement no validator has a sentence for is named and no more.
    ("f = lambda: break", _ONE_EXPRESSION + "break is one"),
    ("f = lambda: continue", _ONE_EXPRESSION + "continue is one"),
    ("f = lambda: class A: pass", _ONE_EXPRESSION + "class is one"),
    # An assignment, in each of the three shapes CPython reports it.
    ("f = lambda: x = 1", _ONE_EXPRESSION + _CANNOT_ASSIGN),
    ("f = lambda: x.y = 1", _ONE_EXPRESSION + _CANNOT_ASSIGN),
    ("f = lambda: a, b = 1, 2", _ONE_EXPRESSION + _CANNOT_ASSIGN),
    ("xs.do(lambda x: y = x)", _ONE_EXPRESSION + _CANNOT_ASSIGN),
    ("g(lambda: 1)(lambda: x = 2)", _ONE_EXPRESSION + _CANNOT_ASSIGN),
    ("f = lambda: x += 1", _ONE_EXPRESSION + _CANNOT_ASSIGN),
    (
        "f = lambda: del x.y",
        _ONE_EXPRESSION
        + "it cannot delete — write del on a line of its own, or send obj.del_attr(name)",
    ),
    ("c.if_true(lambda: x += 1)", _ONE_EXPRESSION + _CANNOT_ASSIGN),
    ("c.if_true(lambda: x -= 1)", _ONE_EXPRESSION + _CANNOT_ASSIGN),
    ("c.if_true(lambda: x.y = 1)", _ONE_EXPRESSION + _CANNOT_ASSIGN),
    ("f(lambda: g(a, b) += 1)", _ONE_EXPRESSION + _CANNOT_ASSIGN),
    ('f(lambda: g(",") **= 1)', _ONE_EXPRESSION + _CANNOT_ASSIGN),
    # --- an assignment spelled := ---
    ("x := 1", "invalid syntax" + _WITH_EQUALS),
    ("x := y := 2", "invalid syntax" + _WITH_EQUALS),
    ("class A:\n    def m(self):\n        x := 1", "invalid syntax" + _WITH_EQUALS),
    # CPython reports the first mistake on the line; the message waits.
    ("x := y size", "invalid syntax" + _WITH_EQUALS),
    (
        "self.x := 1",
        "cannot use assignment expressions with attribute" + _WITH_EQUALS,
    ),
    ("xs[0] := 3", "cannot use assignment expressions with subscript" + _WITH_EQUALS),
    # To the answer of a message, and in a block, it reads as `=` does there.
    ("x.at(0) := 3", _NOT_ASSIGNED + _AT_PUT),
    ("x.len() := 3", _NOT_ASSIGNED + _A_NAME),
    ("f = lambda: x := 1", _ONE_EXPRESSION + _CANNOT_ASSIGN),
    ("f(lambda: x := 1)", _ONE_EXPRESSION + _CANNOT_ASSIGN),
    # A block that opens the line is itself the target CPython names.
    ("lambda: x := 1", _ONE_EXPRESSION + _CANNOT_ASSIGN),
    ("lambda: x = 1", _ONE_EXPRESSION + _CANNOT_ASSIGN),
    # --- a caret that answers ---
    ("^ x", _WITH_RETURN),
    ("^x", _WITH_RETURN),
    ("^ self.x", _WITH_RETURN),
    ("class A:\n    def m(self):\n        ^ self.x", _WITH_RETURN),
    ("c.if_true(lambda: ^ x)", _ONE_EXPRESSION + _DROP_CARET),
    ("f = lambda x: ^x", _ONE_EXPRESSION + _DROP_CARET),
    # --- a block written in brackets ---
    ("[ :x | x + 1 ]", _A_LAMBDA + "x: …"),
    ("[:x | x + 1]", _A_LAMBDA + "x: …"),
    ("[ :a :b | a + b ]", _A_LAMBDA + "a, b: …"),
    ("x = [ :a | a ]", _A_LAMBDA + "a: …"),
    ("xs.do([ :x | x.print() ])", _A_LAMBDA + "x: …"),
    # --- a character literal ---
    ("$a", _A_STRING_OF_ONE + "'a'"),
    ("x = $a", _A_STRING_OF_ONE + "'a'"),
    ("x = $1", _A_STRING_OF_ONE + "'1'"),
    ("f($a)", _A_STRING_OF_ONE + "'a'"),
    # --- a period that closes a statement ---
    ("x.print().", _DROP_PERIOD),
    ("x.print().  ", _DROP_PERIOD),
    ("x = y.", _DROP_PERIOD),
    ("x.", _DROP_PERIOD),
    ("x = (1).", _DROP_PERIOD),
    ("x.print().\ny.print().", _DROP_PERIOD),
    # --- a message written without its dot ---
    ("x print", _a_message("print", "obj.print()")),
    ("x print.", _a_message("print", "obj.print()")),
    ("3 factorial", _a_message("factorial", "obj.factorial()")),
    ("'hi' print", _a_message("print", "obj.print()")),
    ("f(x) print", _a_message("print", "obj.print()")),
    ("f = lambda x: x print", _a_message("print", "obj.print()")),
    ("x at: 0", _a_message("at:", "obj.at(…)")),
    ("x at: 0 put: 3", _a_message("at:put:", "obj.at_put(…)")),
    ("d at: 'k: v' put: 1", _a_message("at:put:", "obj.at_put(…)")),
    (
        "(x > 3) ifTrue: [1] ifFalse: [2]",
        _a_message("ifTrue:ifFalse:", "obj.if_true_if_false(…)"),
    ),
    # A parameter of a block, in brackets or after `lambda`, is no part of
    # the selector.
    ("xs do: [ :a :b | a ]", _a_message("do:", "obj.do(…)")),
    (
        "xs inject: 0 into: lambda a, b: a + b",
        _a_message("inject:into:", "obj.reduce(…)"),
    ),
    # A comma or a semicolon ends the selector: what follows is the next
    # element of a tuple, or the next statement.
    ("x at: 0, y at: 1", _a_message("at:", "obj.at(…)")),
    ("t = x at: 0, y put: 1", _a_message("at:", "obj.at(…)")),
    ("x at: 0; y put: 1", _a_message("at:", "obj.at(…)")),
    # A selector the `does not understand` table translates is spelled its way.
    ("xs size", _a_message("size", "obj.len()")),
    ("xs size == 0", _a_message("size", "obj.len()")),
    ("return x size", _a_message("size", "obj.len()")),
    ("xs collect: [ :e | e ]", _a_message("collect:", "obj.map(…)")),
    ("x isNil", _a_message("isNil", "obj.is_none()")),
    ("x isNil ifTrue: [ 1 ]", _a_message("isNil", "obj.is_none()")),
    ("x isNil ifTrue: [1]", _a_message("isNil", "obj.is_none()")),
    ("x > 3 ifTrue: [ 'big' print ]", _a_message("ifTrue:", "obj.if_true(…)")),
    ("xs first", _a_message("first", "obj.at(0)")),
    (
        "5 timesRepeat: [ 1 ]",
        _a_message("timesRepeat:", "range(n).do(lambda item: …)"),
    ),
    # A slip has the same report, which is why the hint says "if".
    ("x = y z", _a_message("z", "obj.z()")),
    ("x = y size", _a_message("size", "obj.len()")),
    ("retrun x", _a_message("x", "obj.x()")),
    # Two parameters of a block with no comma: inside brackets, and still a
    # bare `invalid syntax` at the second name.
    ("f(lambda a b: 1)", _a_message("b:", "obj.b(…)")),
    # --- a message written without its dot, inside brackets ---
    ("f(x print)", _or_a_message("print", "obj.print()")),
    ("xs.do(lambda x: x print)", _or_a_message("print", "obj.print()")),
    ("f('a' print)", _or_a_message("print", "obj.print()")),
    ("f(x.at(0) print)", _or_a_message("print", "obj.print()")),
    ("f(x print, y)", _or_a_message("print", "obj.print()")),
    ("f(xs size)", _or_a_message("size", "obj.len()")),
    # A message of the reader's own class, which no table holds.
    ("f(x area)", _or_a_message("area", "obj.area()")),
    ("f(x isNil ifTrue: [1])", _or_a_message("isNil", "obj.is_none()")),
    # A list or a set holds a unary message as a parenthesis does. A block
    # with no parameters, `[ x print ]`, is read the same way.
    ("[x print]", _or_a_message("print", "obj.print()")),
    ("[ x print ]", _or_a_message("print", "obj.print()")),
    # The block is on a line of its own, and its bracket on the one above.
    ("c.if_true(\n    lambda: x print\n)", _or_a_message("print", "obj.print()")),
    ("c.if_true(\n    lambda: x at: 0\n)", _or_a_message("at:", "obj.at(…)")),
    ("xs.do(lambda x: x at: 0 put: 1)", _or_a_message("at:put:", "obj.at_put(…)")),
    ("y = (x at: 0)", _or_a_message("at:", "obj.at(…)")),
    ("f(x at: 0)", _or_a_message("at:", "obj.at(…)")),
    ("f(x at: 0 put: 1)", _or_a_message("at:put:", "obj.at_put(…)")),
    ("f(xs collect: [ :e | e ])", _or_a_message("collect:", "obj.map(…)")),
    # The next argument is no part of the selector.
    ("f(x at: 0, y at: 1)", _or_a_message("at:", "obj.at(…)")),
    # The parenthesis is what the name is directly in, whatever is around it
    # and whatever closed before it.
    ("[f(x at: 0)]", _or_a_message("at:", "obj.at(…)")),
    ("f(g(1), x at: 0)", _or_a_message("at:", "obj.at(…)")),
    # A missing comma has the same report, which is why the hint says "or, if".
    ("f(a b)", _or_a_message("b", "obj.b()")),
    ("f(a, b c)", _or_a_message("c", "obj.c()")),
]

_UNHINTED: list[str] = [
    # Other literals CPython refuses.
    "x = 1abc",
    "1abc",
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
    "xs.do(lambda x: x.print(), return)",
    "f = lambda: (return 1)",
    "f((lambda: 1), x += 1)",
    # Directly after a block's colon, and no statement.
    "f = lambda: = 1",
    "f = lambda: else 1",
    # Inside a block, and not a statement the hints name.
    "f = lambda: x: int = 1",
    # `:=` inside a call's parentheses, where `=` would name an argument.
    "f(x.at(0) := 3)",
    # A caret where no statement and no block begins: an operator with no
    # left operand.
    "x = ^ y",
    "f(^ x)",
    "f = lambda: x ^",
    # A bracket that opens on a colon and no parameters and bar.
    "f([ : ])",
    "[ :x ]",
    # A dollar sign that no character follows, or that a string does.
    "x = $ ",
    "x = $",
    "x = $'a'",
    # Two periods: CPython stops at the second, not at the end of the line.
    "x..",
    # Two expressions in one block: CPython cannot tell it from a missing comma.
    "c.if_true(lambda: a.print() b.print())",
    "xs.do(lambda x:\n    x.print()\n    x.print())",
    "x = lambda: 1 +",
    # A missing comma whose second expression is no name alone: a literal, a
    # call, an expression that opens with a keyword, a named argument.
    "[1 2 3]",
    "f(1 2)",
    "f(a b(1))",
    "f(a not b)",
    "f(a b if c else d)",
    "f(x=1 y=2)",
    "f(a b = 1)",
    # A name and a colon directly in a dict, a slice, a list or a set.
    "{k: 1 j: 2}",
    "xs[a b: c]",
    "[x at: 0]",
    "{x at: 0}",
    # The two names are on two lines, and the report quotes one.
    "f(x\n  print)",
    "f(a\n  b)",
    # What keeps a name from being a message outside brackets keeps it
    # inside: a keyword before it, a statement keyword opening the line.
    "None print",
    "f(None print)",
    "f(True print)",
    "class A(B C):\n    pass",
    "assert f(a b)",
    # Brackets that hold no expressions: CPython asks about no comma there.
    "def f(a b):\n    pass",
    "from m import (a b)",
    # A Python keyword where a selector would be.
    "x class",
    "x not",
    "x and: [ 1 ]",
    # A name that opens a statement of its own on the same line.
    "x = 1 y = 2",
    "x y := 1",
    "x.print() y.print()",
    # No receiver on the line: none at all, one with no space after it, a
    # keyword, and a statement that opens with one.
    "x = y \\\n z",
    "'a'x",
    "x = y; pass z",
    "import os sys",
    "class Foo Bar:\n    pass",
    # A value follows the value, and no name.
    "x 'a'",
    # Smalltalk spellings no family reads: a radix number, two operators
    # Python lacks, and a comment in double quotes before a statement.
    "16r1F",
    "x ~= y",
    "x -> y",
    '"note" x.print()',
    # The rest of the inventory.
    "x = not",
    "x = 1 if y",
    "if x",
    "x = 1 +",
    "x = (1",
    'x = "abc',
    "class A:\npass",
    "  x = 1",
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


# --- a statement inside a block ---


@pytest.mark.parametrize(
    ("source", "sentence", "offset"),
    [
        ("f = lambda: return 1", "invalid syntax", 13),
        ("f = lambda: x += 1", "invalid syntax", 15),
        ("f = lambda: x = 1", "cannot assign to lambda", 5),
        (
            "xs.do(lambda x: y = x)",
            'expression cannot contain assignment, perhaps you meant "=="?',
            7,
        ),
    ],
)
def test_a_statement_in_a_block_is_still_what_cpython_reports(
    source: str, sentence: str, offset: int
) -> None:
    error = _cpython(source)
    assert (error.msg, error.offset) == (sentence, offset)


@pytest.mark.parametrize("keyword", sorted(FORBIDDEN_STATEMENTS))
def test_every_statement_the_hints_quote_a_validator_for_has_a_topic(
    keyword: str,
) -> None:
    # A topic renamed in `poop/explain.py` would leave the hint with nothing
    # to quote, and it would fall back to naming the statement in silence.
    topic = FORBIDDEN_STATEMENTS[keyword]
    assert topic in SNIPPETS
    assert _message(f"f = lambda: {keyword} x") == (
        _ONE_EXPRESSION + Interpreter().explain(topic)[0]
    )


def test_a_forbidden_statement_with_no_validator_to_quote_is_named() -> None:
    with pytest.raises(ParseError) as info:
        Interpreter(validators=[]).transform_source("f = lambda: raise ValueError")
    assert info.value.message == _ONE_EXPRESSION + "raise is one"


# --- an assignment spelled := ---


@pytest.mark.parametrize(
    ("source", "sentence", "offset"),
    [
        ("x := 1", "invalid syntax", 3),
        ("self.x := 1", "cannot use assignment expressions with attribute", 1),
        ("x.at(0) := 3", "cannot use assignment expressions with function call", 1),
    ],
)
def test_an_assignment_spelled_with_a_colon_is_still_what_cpython_reports(
    source: str, sentence: str, offset: int
) -> None:
    error = _cpython(source)
    assert (error.msg, error.offset) == (sentence, offset)


# --- a caret that answers ---


@pytest.mark.parametrize(
    ("source", "offset"),
    [("^ x", 1), ("class A:\n    def m(self):\n        ^ self.x", 9)],
)
def test_a_caret_at_the_start_is_still_what_cpython_reports(
    source: str, offset: int
) -> None:
    error = _cpython(source)
    assert (error.msg, error.offset) == ("invalid syntax", offset)


# --- a block written in brackets ---


def test_a_block_in_brackets_is_still_what_cpython_reports() -> None:
    error = _cpython("[ :x | x + 1 ]")
    assert (error.msg, error.offset) == ("invalid syntax", 3)


# --- a character literal ---


def test_a_dollar_sign_is_still_what_cpython_reports() -> None:
    error = _cpython("x = $a")
    assert (error.msg, error.offset) == ("invalid syntax", 5)


# --- a period that closes a statement ---


def test_a_closing_period_is_still_what_cpython_reports() -> None:
    error = _cpython("x.print().")
    assert (error.msg, error.offset) == ("invalid syntax", 11)


# --- a message written without its dot ---


@pytest.mark.parametrize(
    ("source", "sentence", "offset"),
    [
        ("x print", "invalid syntax", 3),
        ("x at: 0", "invalid syntax", 3),
        # Inside brackets the report is a missing comma's, at the first name.
        ("f(x print)", _A_COMMA, 3),
    ],
)
def test_two_names_in_a_row_are_still_what_cpython_reports(
    source: str, sentence: str, offset: int
) -> None:
    error = _cpython(source)
    assert (error.msg, error.offset) == (sentence, offset)


@pytest.mark.parametrize(
    ("source", "start", "end"),
    [
        ("f(x print)", (1, 3), (1, 10)),
        # A keyword message: the range ends at the first part's name.
        ("f(x at: 0)", (1, 3), (1, 7)),
        # A call after a name: the range ends at its closing parenthesis.
        ("f(a b(1))", (1, 3), (1, 9)),
        ("f(a\n  b)", (1, 3), (2, 4)),
    ],
)
def test_a_missing_comma_s_range_is_still_what_cpython_reports(
    source: str, start: tuple[int, int], end: tuple[int, int]
) -> None:
    # The range covers the two expressions CPython found side by side, which
    # is how the hint finds the second one.
    error = _cpython(source)
    assert error.msg == _A_COMMA
    assert (error.lineno, error.offset) == start
    assert (error.end_lineno, error.end_offset) == end


def test_a_message_hint_spells_a_smalltalk_selector_as_the_table_does() -> None:
    # The table is `does not understand`'s. A row renamed there must rename
    # the hint with it, or the two would answer one selector two ways.
    assert _message("xs size") == _a_message(
        "size", f"obj.{SMALLTALK_SELECTORS['size']}()"
    )


def test_a_report_with_no_position_is_not_read_for_a_hint() -> None:
    # Offset 0 is what `codeop` gives a mistake at the end of an input it
    # compiled with no newline. The REPL shows a file's report of that text
    # in its place; a report that points nowhere has no token to read.
    report = SyntaxError("invalid syntax", ("<repl>", 1, 0, "x.print()."))
    assert hinted(report) is None


def test_a_report_with_no_end_is_not_read_for_a_hint() -> None:
    # A `SyntaxError` built with four details has no range. Without the end
    # there is no telling which name on the line is the second expression.
    report = SyntaxError(_A_COMMA, ("<file>", 1, 3, "f(x print)"))
    assert hinted(report) is None


def test_a_colon_assignment_after_a_block_is_still_what_cpython_reports() -> None:
    error = _cpython("lambda: x := 1")
    assert (error.msg, error.offset) == (
        "cannot use assignment expressions with lambda",
        1,
    )
