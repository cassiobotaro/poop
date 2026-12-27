"""The operator path's wording, and the pin that keeps it honest.

`poop_message` is the one place POOP reads another language's error text, so it
carries a risk none of the other rewordings do: CPython can change the sentence
under it. Python 3.14 already rewrote the unhashable-key error. The pins below
run the real operations and assert the shapes are still the ones the patterns
match — an upgrade that reworded them would leave the translation silently
falling through to Python's own text, and these fail instead.
"""

import sys
from typing import Any

import pytest

from poop.errors import ExecutionError, PoopError
from poop.interpreter import Interpreter
from poop.types._message import (
    article,
    binary_refusal,
    cannot_be_hashed,
    poop_message,
    withheld_builtin,
)
from poop.types.int import Int
from poop.types.list import List
from poop.types.object import Object
from poop.types.string import Str


def test_arithmetic_shape_is_still_what_cpython_emits() -> None:
    # Pinned through POOP's own types, which is the only shape that matters:
    # raw `"a" + 1` answers `can only concatenate str (not "int") to str`,
    # str's own special case. A POOP Str is not a str, so both operands
    # answer NotImplemented and CPython falls back to the generic sentence.
    with pytest.raises(TypeError) as info:
        _ = Str("a") + Int(1)
    assert str(info.value) == "unsupported operand type(s) for +: 'str' and 'int'"


def test_comparison_shape_is_still_what_cpython_emits() -> None:
    with pytest.raises(TypeError) as info:
        _ = Int(1) < Str("a")
    assert str(info.value) == "'<' not supported between instances of 'int' and 'str'"


def test_arithmetic_failure_reads_as_a_refused_message() -> None:
    with pytest.raises(TypeError) as info:
        _ = Str("a") + Int(1)
    assert poop_message(info.value) == "str does not understand #+ with an int"


def test_comparison_failure_reads_as_a_refused_message() -> None:
    with pytest.raises(TypeError) as info:
        _ = Int(1) < Str("a")
    assert poop_message(info.value) == "int does not understand #< with a str"


def test_a_sort_surfaces_the_same_wording_from_inside_cpython() -> None:
    with pytest.raises(TypeError) as info:
        List(Int(1), Str("a")).sorted()
    assert poop_message(info.value) == "str does not understand #< with an int"


def test_pow_and_divmod_lose_the_builtin_call_from_the_selector() -> None:
    # CPython names these by the builtin that also reaches them; POOP has no
    # `pow()` or `divmod()` call, so the selector is the operator or message.
    with pytest.raises(TypeError) as info:
        _ = Int(2) ** Str("a")
    assert poop_message(info.value) == "int does not understand #** with a str"


def test_an_unmatched_message_passes_through_unchanged() -> None:
    # The degradation path: a shape POOP does not recognise must survive, not
    # crash or come back mangled.
    assert poop_message(ValueError("step must not be zero")) == "step must not be zero"


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("int", "an int"),
        ("object", "an object"),
        ("str", "a str"),
        ("list", "a list"),
        ("", "a "),
    ],
)
def test_article_reads(name: str, expected: str) -> None:
    assert article(name) == expected


def test_binary_refusal_matches_message_not_understood_s_shape() -> None:
    # Deliberately the same register: `int does not understand #plus`. It is
    # the same kind of refusal, so it should read like one.
    assert binary_refusal("str", "+", "int") == "str does not understand #+ with an int"


# `no_hash` bans `hash(x)` and names `obj.hash()`; the substitute
# answered CPython's bare `unhashable type: 'list'` on nine receivers, while the
# two places that reach the same condition — a set element and a dict key —
# answered a sentence that says where the value was going.
@pytest.mark.parametrize(
    "source",
    [
        "[1, 2].hash()",
        '{"a": 1}.hash()',
        "{1, 2}.hash()",
        'bytearray(b"ab").hash()',
        '{"a": 1}.keys().hash()',
        '{"a": 1}.items().hash()',
        "([1, 2],).hash()",
    ],
)
def test_hash_says_why_and_where(source: str) -> None:
    with pytest.raises(PoopError) as info:
        Interpreter().run_source(source + "\n")
    message = str(info.value)
    assert "cannot be hashed" in message
    assert "a set element or a dict key" in message
    # CPython's own text is kept in parentheses, as the storage sites keep it.
    assert "unhashable type:" in message


def test_hash_and_the_storage_sites_name_the_same_class() -> None:
    # The disagreement the item was: one condition, three call sites, and only
    # `hash` spoke CPython.
    def failure(source: str) -> str:
        with pytest.raises(PoopError) as info:
            Interpreter().run_source(source + "\n")
        return str(info.value)

    assert "'list'" in failure("[1].hash()")
    assert "'list'" in failure("{[1]}")
    assert "'list'" in failure("{}.at_put([1], 2)")


def test_a_writable_memoryview_gets_its_own_reason() -> None:
    # A `ValueError`, not the `TypeError` the rewrite matches, and the only
    # sentence in the language that said *object* where POOP says receiver.
    with pytest.raises(PoopError) as info:
        Interpreter().run_source('memoryview(bytearray(b"ab")).hash()\n')
    message = str(info.value)
    assert "a memoryview over a bytearray cannot be hashed" in message
    assert "writable" not in message
    assert "object" not in message


def test_a_hashable_receiver_still_answers_its_hash() -> None:
    Interpreter().run_source('("abc".hash() == "abc".hash()).assert_()\n')
    Interpreter().run_source('memoryview(b"ab").hash()\n')


def test_an_unmatched_type_error_passes_through() -> None:
    # The rule `_message`'s docstring sets for every rewrite in it: anything
    # unrecognised degrades to the old behaviour rather than to a crash.
    assert cannot_be_hashed(TypeError("something else entirely")) is None
    assert cannot_be_hashed(TypeError("unhashable type: 'list'")) is not None


def test_a_type_error_that_is_not_about_hashing_is_re_raised() -> None:
    # The pass-through branch. No wrapper produces one, so it is built here:
    # the point of the rule is that an upstream rewording degrades to CPython's
    # sentence rather than to a wrong POOP one.
    class Odd(Object):
        __slots__ = ()

        def __hash__(self) -> int:
            raise TypeError("something else entirely")

    with pytest.raises(TypeError, match="something else entirely"):
        Odd().hash()


# the withheld builtins


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("copyright", "'copyright' is a Python builtin POOP does not offer"),
        ("NotImplemented", "'NotImplemented' is a Python builtin POOP does not offer"),
        (
            "SystemError",
            "'SystemError' is a Python exception POOP does not mirror",
        ),
    ],
    ids=["copyright", "NotImplemented", "SystemError"],
)
def test_a_withheld_builtin_says_poop_chose_not_to_offer_it(
    name: str, expected: str
) -> None:
    assert withheld_builtin(name) == expected


@pytest.mark.parametrize(
    "name", ["super", "banana", "frozendict", "sentinel", "int", "ValueError"]
)
def test_only_a_withheld_builtin_is_reworded(name: str) -> None:
    # An allowed one (`super`) never raises; a misspelt variable is not a
    # builtin; a rewritten name (`int`, and the two 3.15 wrappers) and a
    # mirrored exception are reached by every program — so `:explain
    # frozendict` must not claim POOP withholds it.
    assert withheld_builtin(name) is None


def test_a_name_error_on_a_withheld_builtin_reads_as_a_choice() -> None:
    with pytest.raises(PoopError) as info:
        Interpreter().run_source("copyright.print()")
    assert info.value.message == (
        "NameError: 'copyright' is a Python builtin POOP does not offer"
    )


def test_a_name_error_on_a_misspelt_variable_is_untouched() -> None:
    with pytest.raises(PoopError, match="name 'banana' is not defined"):
        Interpreter().run_source("banana.print()")


@pytest.mark.parametrize(
    ("source", "hint"),
    [
        ("total = 1\ntotl.print()", "did you mean total?"),
        ("lisst", "did you mean list?"),
        ("counter()", "did you mean Counter?"),
        (
            "class A:\n    def f(self, amount): return amout\nA().f(1)",
            "did you mean amount?",
        ),
        ("math.sqrt(2)", "math is already in scope as Math, as in Math.sqrt(2)"),
    ],
)
def test_a_misspelt_name_is_hinted_in_the_report(source: str, hint: str) -> None:
    with pytest.raises(PoopError) as info:
        Interpreter().run_source(source)
    assert info.value.message.startswith("NameError: name '")
    assert info.value.message.endswith(f"' is not defined — {hint}")


@pytest.mark.parametrize("source", ["banana", 'NameError.raise_("lisst")'])
def test_a_name_with_nothing_close_has_no_hint(source: str) -> None:
    with pytest.raises(PoopError) as info:
        Interpreter().run_source(source)
    assert "—" not in info.value.message


def test_a_handler_reads_the_sentence_without_the_hint(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "Try(lambda: lisst).except_(NameError, lambda e: e.print()).run()"
    )
    assert capsys.readouterr().out == "NameError: name 'lisst' is not defined\n"


def test_the_caught_path_reads_the_same_sentence(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "Try(lambda: SystemError).except_(NameError, lambda e: e.print()).run()"
    )
    assert capsys.readouterr().out == (
        "NameError: 'SystemError' is a Python exception POOP does not mirror\n"
    )


# --- the decimal digit limit ---
#
# CPython refuses to write out, or to read, an `int` of more than
# `sys.get_int_max_str_digits()` decimal digits, and its remedy is a call no
# POOP program can make.

_LIMIT = sys.get_int_max_str_digits()
_REMEDY = "use sys.set_int_max_str_digits() to increase the limit"


def test_the_digit_limit_shapes_are_still_what_cpython_emits() -> None:
    with pytest.raises(ValueError) as writing:
        str(10**5000)
    assert str(writing.value) == (
        f"Exceeds the limit ({_LIMIT} digits) for integer string conversion; {_REMEDY}"
    )
    with pytest.raises(ValueError) as reading:
        int("9" * 5000)
    assert str(reading.value) == (
        f"Exceeds the limit ({_LIMIT} digits) for integer string conversion: "
        f"value has 5000 digits; {_REMEDY}"
    )


def test_writing_out_a_long_int_names_the_limit_and_a_way_out() -> None:
    with pytest.raises(ValueError) as info:
        str(10**5000)
    assert poop_message(info.value) == (
        f"an int of more than {_LIMIT} digits cannot be written in decimal — send it #hex"
    )


def test_reading_a_long_int_names_the_limit_and_the_count() -> None:
    with pytest.raises(ValueError) as info:
        int("9" * 5000)
    assert poop_message(info.value) == (
        f"int reads at most {_LIMIT} decimal digits, got 5000"
    )


# --- an assignment to a property ---


class _Computes:
    @property
    def total(self) -> int:
        return 1


def test_the_setter_shape_is_still_what_cpython_emits() -> None:
    with pytest.raises(AttributeError) as info:
        _Computes().total = 5  # ty: ignore[invalid-assignment] — the refusal is the point
    assert str(info.value) == "property 'total' of '_Computes' object has no setter"


def test_an_assignment_to_a_property_offers_no_setter() -> None:
    # POOP's sentence says the attribute is computed, which is what a
    # property with no setter is.
    with pytest.raises(AttributeError) as info:
        _Computes().total = 5  # ty: ignore[invalid-assignment]
    assert poop_message(info.value) == (
        "_Computes computes #total — it cannot be assigned; "
        "change the state it is computed from"
    )


# --- a call on a value that is no block ---


def test_the_not_callable_shape_is_still_what_cpython_emits() -> None:
    value: Any = Int(1)
    with pytest.raises(TypeError) as info:
        value()
    assert str(info.value) == "'int' object is not callable"


def test_a_call_on_a_value_says_it_is_no_block() -> None:
    value: Any = Int(1)
    with pytest.raises(TypeError) as info:
        value()
    assert poop_message(info.value) == "an int cannot be called — it is not a block"


def test_a_python_object_refuses_a_message_in_poop_s_words() -> None:
    # ADR 284: CPython's `'int' object has no attribute 'nope'`, read off the
    # exception's own `obj` and `name`.
    with pytest.raises(AttributeError) as exc_info:
        _ = getattr(1, "nope")  # noqa: B009 — the miss CPython words
    assert poop_message(exc_info.value) == (
        "int does not understand #nope — it is Python's own object "
        "and answers no POOP message"
    )


@pytest.mark.parametrize(
    "obj",
    [Object(), Object, None],
    ids=["a-poop-value", "a-poop-class", "no-object"],
)
def test_a_poop_receiver_keeps_its_own_sentence(obj: object) -> None:
    assert (
        poop_message(AttributeError("as raised", name="nope", obj=obj)) == "as raised"
    )


@pytest.mark.parametrize(
    ("source", "printed"),
    [
        ("type Pair = tuple[int, int]\nPair.repr()", "typing.TypeAliasType"),
        ("T = Typing.TypeVar('T')\nT.print()", "typing.TypeVar"),
        ("Typing.Optional.print()", "typing.Optional"),
        ("Typing.Generic.print()", "typing.Generic"),
    ],
    ids=["an-alias", "a-type-variable", "a-special-form", "a-class"],
)
def test_a_typing_object_refuses_a_message_in_poop_s_words(
    source: str, printed: str
) -> None:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    assert f"{printed} does not understand #" in str(exc_info.value)
    assert "it is typing's own object and answers no POOP message" in str(
        exc_info.value
    )
