import decimal

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.decimal_ import Decimal
from poop.types.decimal_context import Context
from poop.types.decimal_signals import mirror_of, native_answer
from poop.types.int import Int
from poop.types.string import Str
from poop.types.tuple import Tuple


@pytest.fixture(autouse=True)
def _fresh_context() -> object:
    # Programs below change the thread's context; each test starts from
    # Python's default and leaves it there.
    decimal.setcontext(decimal.Context())
    yield
    decimal.setcontext(decimal.Context())


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _lines(source: str, capsys: pytest.CaptureFixture[str]) -> list[str]:
    return _printed(source, capsys).splitlines()


# --- the class carries the module ---


def test_decimal_mirrors_every_name_of_the_decimal_module() -> None:
    # `DecimalTuple` is left out: `as_tuple` answers one, and none is built by hand.
    mirrored = {name for name in vars(Decimal) if is_message(name)}
    expected = {name for name in dir(decimal) if is_message(name)} - {
        "Decimal",
        "DecimalTuple",
    }
    assert expected <= mirrored


def test_decimal_answers_every_method_of_python_s_decimal() -> None:
    mirrored = {name for name in vars(Decimal) if is_message(name)}
    expected = {name for name in dir(decimal.Decimal) if is_message(name)}
    assert expected <= mirrored


def test_context_answers_every_method_of_python_s_context() -> None:
    mirrored = {name for name in vars(Context) if is_message(name)}
    expected = {name for name in dir(decimal.Context) if is_message(name)}
    assert expected <= mirrored


def test_decimal_is_named_decimal(capsys: pytest.CaptureFixture[str]) -> None:
    assert _lines(
        'Decimal.name().print()\nDecimal("1").class_name().print()', capsys
    ) == [
        "Decimal",
        "Decimal",
    ]


def test_decimal_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Decimal = 1")


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("ROUND_HALF_UP", "ROUND_HALF_UP"),
        ("ROUND_HALF_EVEN", "ROUND_HALF_EVEN"),
        ("MAX_PREC", str(decimal.MAX_PREC)),
        ("HAVE_CONTEXTVAR", "True"),
    ],
)
def test_module_constants_are_attributes(
    name: str, value: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Decimal.{name}.print()", capsys) == f"{value}\n"


# --- building a value ---


@pytest.mark.parametrize(
    ("source", "printed"),
    [
        ('Decimal("1.10")', "1.10"),
        ("Decimal(5)", "5"),
        ("Decimal(True)", "1"),
        ("Decimal(0.5)", "0.5"),
        ("Decimal()", "0"),
        ('Decimal(Decimal("2.5"))', "2.5"),
        ("Decimal((1, (3, 1, 4), -2))", "-3.14"),
        (
            "Decimal.from_float(0.1)",
            "0.1000000000000000055511151231257827021181583404541015625",
        ),
        ("Decimal.from_number(3)", "3"),
    ],
)
def test_a_decimal_is_built_from_text_a_number_or_a_tuple(
    source: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{source}.print()", capsys) == f"{printed}\n"


def test_invalid_text_raises_invalid_operation(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        'Try(lambda: Decimal("abc")).except_(Decimal.InvalidOperation, '
        "lambda e: e.print()).run()",
        capsys,
    )
    assert out == "InvalidOperation: 'abc' is not a valid Decimal\n"


def test_a_set_is_refused_in_poop_s_words() -> None:
    assert "TypeError: conversion from set to Decimal is not supported" in _refusal(
        "Decimal({1})"
    )


def test_repr_is_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed('Decimal("1.10").repr().print()', capsys) == "Decimal('1.10')\n"


def test_format_reads_the_payload(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed('"{:.2f}".format(Decimal("2.205")).print()', capsys) == "2.20\n"


def test_int_and_float_convert_a_decimal(capsys: pytest.CaptureFixture[str]) -> None:
    assert _lines(
        'int(Decimal("2.7")).print()\nfloat(Decimal("2.5")).print()', capsys
    ) == [
        "2",
        "2.5",
    ]


# --- operators: Decimal, int and bool mix; float does not ---


@pytest.mark.parametrize(
    ("source", "printed"),
    [
        ('Decimal("1.10") + Decimal("2.205")', "3.305"),
        ('Decimal("1.10") + 1', "2.10"),
        ('1 + Decimal("1.10")', "2.10"),
        ('Decimal("1.10") * 3', "3.30"),
        ('3 - Decimal("0.5")', "2.5"),
        ("Decimal(1) / 4", "0.25"),
        ("Decimal(7) // 2", "3"),
        ("Decimal(-7) % 2", "-1"),
        ("Decimal(2) ** 10", "1024"),
        ("2 ** Decimal(3)", "8"),
        ("Decimal(1) + True", "2"),
        ('Decimal("1.5").negated()', "-1.5"),
        ('Decimal("-1.5").abs()', "1.5"),
        ("Decimal(7).divmod(2)", "3 1"),
        ("Decimal(2).pow(10, 1000)", "24"),
        ('Decimal("5.5") - 2', "3.5"),
        ('Decimal("5.5") - Decimal("0.25")', "5.25"),
    ],
)
def test_arithmetic_with_ints_answers_a_decimal(
    source: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({source}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize("source", ['Decimal("1.1") + 1.5', '1.5 * Decimal("2")'])
def test_arithmetic_with_a_float_is_refused(source: str) -> None:
    assert "TypeError" in _refusal(f"({source}).print()")


@pytest.mark.parametrize(
    ("source", "printed"),
    [
        ('Decimal("0.5") == 0.5', "True"),
        ('0.5 == Decimal("0.5")', "True"),
        ('Decimal("1.10") == 1.1', "False"),
        ("Decimal(1) == 1", "True"),
        ("Decimal(1) == True", "True"),
        ('Decimal("1.5") < 2', "True"),
        ('2.5 > Decimal("1.5")', "True"),
        ('Decimal("1") == "1"', "False"),
    ],
)
def test_comparison_spans_the_real_numbers(
    source: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({source}).print()", capsys) == f"{printed}\n"


def test_a_decimal_hashes_as_the_equal_int(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("{Decimal(1): 'one'}.at(1).print()", capsys) == "one\n"


# --- messages, under Python's names ---


@pytest.mark.parametrize(
    ("source", "printed"),
    [
        ('Decimal("2.675").quantize(Decimal("0.01"))', "2.68"),
        (
            'Decimal("2.665").quantize(Decimal("0.01"), rounding=Decimal.ROUND_HALF_UP)',
            "2.67",
        ),
        ("Decimal(2).sqrt()", "1.414213562373095048801688724"),
        ('Decimal("1.200").normalize()', "1.2"),
        ('Decimal("2.5").round()', "2"),
        ('Decimal("2.567").round(2)', "2.57"),
        ('Decimal("-2.5").floor()', "-3"),
        ('Decimal("2.1").ceil()', "3"),
        ('Decimal("-2.7").trunc()', "-2"),
        ('Decimal("1.5").is_nan()', "False"),
        ('Decimal("NaN").is_nan()', "True"),
        ('Decimal("1.20").as_tuple()', "0 (1, 2, 0) -2"),
        ('Decimal("0.75").as_integer_ratio()', "3 4"),
        ('Decimal("1E+3").to_eng_string()', "1E+3"),
        ('Decimal("1.5").number_class()', "+Normal"),
        ('Decimal("3").max(5)', "5"),
        ('Decimal("2").fma(3, 4)', "10"),
        ('Decimal("1.5").same_quantum(Decimal("2.5"))', "True"),
        ('Decimal("1").exp()', "2.718281828459045235360287471"),
        ('Decimal("2.5").to_integral_value(rounding=Decimal.ROUND_UP)', "3"),
    ],
)
def test_messages_answer_what_python_s_methods_answer(
    source: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{source}.print()", capsys) == f"{printed}\n"


def test_a_wrong_rounding_names_the_constants() -> None:
    assert (
        "rounding must be one of Decimal's ROUND_ constants, as in Decimal.ROUND_HALF_UP"
        in _refusal('Decimal("1").quantize(1, rounding="UP")')
    )


def test_a_float_operand_of_a_message_is_refused() -> None:
    assert "conversion from float to Decimal is not supported" in _refusal(
        'Decimal("1").compare(1.5)'
    )


# --- contexts ---


def test_the_context_s_settings_are_attributes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
ctx = Decimal.getcontext()
ctx.prec.print()
ctx.prec = 6
(Decimal(1) / 7).print()
ctx.rounding = Decimal.ROUND_DOWN
(Decimal(2) / 3).print()
"""
    assert _lines(source, capsys) == ["28", "0.142857", "0.666666"]


def test_a_setting_of_the_wrong_kind_is_refused() -> None:
    assert "TypeError: prec must be an int, got a str" in _refusal(
        'Decimal.getcontext().prec = "6"'
    )


def test_a_setting_out_of_range_keeps_python_s_sentence() -> None:
    assert "ValueError: valid range for prec is [1, MAX_PREC]" in _refusal(
        "Decimal.getcontext().prec = 0"
    )


def test_localcontext_is_entered_with_with(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
With(lambda: Decimal.localcontext(prec=3)).do(lambda c: (Decimal(1) / 7).print())
(Decimal(1) / 7).print()
"""
    assert _lines(source, capsys) == ["0.143", "0.1428571428571428571428571429"]


def test_a_context_s_operations_are_messages(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
ctx = Decimal.Context(prec=5)
ctx.divide(1, 7).print()
ctx.add(Decimal("1.00001"), 1).print()
ctx.power(2, 10).print()
ctx.create_decimal("3.14159265").print()
ctx.Etiny().print()
"""
    assert _lines(source, capsys) == ["0.14286", "2.0000", "1024", "3.1416", "-1000003"]


def test_setcontext_replaces_the_thread_s_context(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Decimal.setcontext(Decimal.ExtendedContext)
Decimal.getcontext().prec.print()
(Decimal(1) / 0).print()
"""
    assert _lines(source, capsys) == ["9", "Infinity"]


def test_context_takes_its_settings_by_keyword() -> None:
    assert "Context takes its settings by keyword" in _refusal("Decimal.Context(6)")


def test_an_unknown_setting_is_named() -> None:
    assert "'precision' is not a Context setting" in _refusal(
        "Decimal.Context(precision=6)"
    )


# --- signals ---


def test_a_signal_is_caught_by_its_class(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "Try(lambda: Decimal(1) / 0)"
        ".except_(Decimal.DivisionByZero, lambda e: e.print()).run()"
    )
    assert _printed(source, capsys) == "DivisionByZero: division by zero\n"


def test_a_signal_is_caught_by_its_python_parent(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "Try(lambda: Decimal(1) / 0)"
        ".except_(ZeroDivisionError, lambda e: e.kind().print()).run()"
    )
    assert _printed(source, capsys) == "DivisionByZero\n"


def test_zero_over_zero_names_its_condition(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "Try(lambda: Decimal(0) / 0)"
        ".except_(Decimal.InvalidOperation, lambda e: e.print()).run()"
    )
    assert (
        _printed(source, capsys)
        == "InvalidOperation: zero divided by zero is undefined\n"
    )


def test_traps_arm_a_signal(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Decimal.getcontext().traps.at_put(Decimal.Inexact, True)
Try(lambda: Decimal(1) / 3).except_(Decimal.Inexact, lambda e: e.print()).run()
Decimal.getcontext().traps.at(Decimal.Inexact).print()
"""
    assert _lines(source, capsys) == [
        "Inexact: the result was rounded and is inexact",
        "True",
    ]


def test_flags_record_what_happened(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
ctx = Decimal.getcontext()
ctx.clear_flags()
(Decimal(1) / 3).print()
ctx.flags.at(Decimal.Inexact).print()
ctx.flags.at(Decimal.DivisionByZero).print()
"""
    assert _lines(source, capsys)[1:] == ["True", "False"]


def test_context_built_with_traps(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
ctx = Decimal.Context(traps=[Decimal.Inexact])
Try(lambda: ctx.divide(1, 3)).except_(Decimal.Inexact, lambda e: e.kind().print()).run()
"""
    assert _printed(source, capsys) == "Inexact\n"


def test_a_non_signal_key_is_refused() -> None:
    assert (
        "expects one of Decimal's signals, as in Decimal.Inexact, got an int"
        in _refusal("Decimal.getcontext().traps.at(1)")
    )


@pytest.mark.parametrize(
    ("source", "printed"),
    [
        ('Decimal("1.5").compare(2)', "-1"),
        ('Decimal("1.5").compare_signal(1)', "1"),
        ('Decimal("1.5").compare_total(Decimal("1.50"))', "1"),
        ('Decimal("-1.5").compare_total_mag(1)', "1"),
        ('Decimal("-1.5").copy_abs()', "1.5"),
        ('Decimal("1.5").copy_negate()', "-1.5"),
        ('Decimal("1.5").copy_sign(-1)', "-1.5"),
        ('Decimal("1.5").canonical()', "1.5"),
        ('Decimal("1.5").conjugate()', "1.5"),
        ('Decimal("1.5").real', "1.5"),
        ('Decimal("1.5").imag', "0"),
        ('Decimal("1.5").radix()', "10"),
        ('Decimal("123.45").adjusted()', "2"),
        ('Decimal("100").ln()', "4.605170185988091368035982909"),
        ('Decimal("100").log10()', "2"),
        ('Decimal("100").logb()', "2"),
        ('Decimal("1100").logical_and(1010)', "1000"),
        ('Decimal("1100").logical_or(1010)', "1110"),
        ('Decimal("1100").logical_xor(1010)', "110"),
        ('Decimal("0").logical_invert(Decimal.Context(prec=3))', "111"),
        ('Decimal("-3").max_mag(2)', "-3"),
        ('Decimal("3").min(2)', "2"),
        ('Decimal("-3").min_mag(2)', "2"),
        ('Decimal("1").next_minus(Decimal.Context(prec=3))', "0.999"),
        ('Decimal("1").next_plus(Decimal.Context(prec=3))', "1.01"),
        ('Decimal("1").next_toward(2, Decimal.Context(prec=3))', "1.01"),
        ('Decimal("10").remainder_near(6)', "-2"),
        ('Decimal("12").rotate(1, Decimal.Context(prec=3))', "120"),
        ('Decimal("12").scaleb(2)', "1.2E+3"),
        ('Decimal("12").shift(1, Decimal.Context(prec=3))', "120"),
        ('Decimal("2.5").to_integral()', "2"),
        ('Decimal("2.5").to_integral_exact()', "2"),
        ('Decimal("1").is_canonical()', "True"),
        ('Decimal("1").is_finite()', "True"),
        ('Decimal("Inf").is_infinite()', "True"),
        ('Decimal("1").is_normal()', "True"),
        ('Decimal("NaN").is_qnan()', "True"),
        ('Decimal("-1").is_signed()', "True"),
        ('Decimal("sNaN").is_snan()', "True"),
        ('Decimal("1E-1000000").is_subnormal()', "True"),
        ('Decimal("0").is_zero()', "True"),
        ("(7).divmod(Decimal(2))", "3 1"),
        ("7 // Decimal(2)", "3"),
        ("7 % Decimal(2)", "1"),
        ("1 / Decimal(4)", "0.25"),
        ("bool(Decimal(0))", "False"),
    ],
)
def test_every_message_answers_python_s_value(
    source: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({source}).print()", capsys) == f"{printed}\n"


def test_signal_dicts_list_their_signals(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
traps = Decimal.Context(traps=[Decimal.Inexact]).traps
traps.keys().includes(Decimal.Inexact).print()
traps.values().count(True).print()
traps.items().len().print()
Decimal.Context(flags=Decimal.BasicContext.traps).flags.at(Decimal.Clamped).print()
"""
    assert _lines(source, capsys) == ["True", "1", "9", "True"]


def test_contexts_print_as_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed("Decimal.Context(prec=3, traps=[]).print()", capsys)
    assert out.startswith("Context(prec=3, rounding=ROUND_HALF_EVEN")
    assert "traps=[]" in out


def test_more_context_messages(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
ctx = Decimal.IEEEContext(64)
ctx.prec.print()
ctx.Etop().print()
ctx.radix().print()
ctx.copy().prec.print()
ctx.create_decimal().print()
ctx.create_decimal_from_float(0.5).print()
ctx.clear_traps().print()
ctx.power(2, 10, 1000).print()
ctx.is_zero(0).print()
ctx.fma(2, 3, 4).print()
(ctx == ctx).print()
ctx.capitals = 0
ctx.capitals.print()
"""
    assert _lines(source, capsys) == [
        "16",
        "369",
        "10",
        "16",
        "0",
        "0.5",
        "None",
        "24",
        "True",
        "10",
        "True",
        "0",
    ]


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        ("Decimal.setcontext(None)", "#setcontext expects a Context"),
        (
            'Decimal(1).sqrt(context="x")',
            "#sqrt's context must be a Context, got a str",
        ),
        ("Decimal(1).quantize(1, rounding=1)", "#quantize's rounding must be one of"),
        ("Decimal.Context(traps=5)", "expects a collection of Decimal's signals"),
        ("Decimal.Context(traps={1: True})", "expects one of Decimal's signals"),
        (
            "Decimal.Context(traps={Decimal.Inexact: True})",
            "must name every one of Decimal's signals",
        ),
        ("Decimal(1).pow(2.5, 3)", "pow's modulus is only defined"),
        ('Decimal(1).divmod("x")', "TypeError"),
        (
            "Decimal.getcontext().traps.at(Decimal.DecimalException)",
            "got DecimalException",
        ),
    ],
)
def test_wrong_arguments_are_refused(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


def test_an_absent_setting_keeps_python_s_default(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
ctx = Decimal.Context(prec=None, traps=None, flags=None)
ctx.prec.print()
ctx.traps.at(Decimal.DivisionByZero).print()
ctx.flags.values().count(True).print()
"""
    assert _lines(source, capsys) == ["28", "True", "0"]


def test_a_context_is_a_dict_key_by_identity(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Python's `decimal.Context` hashes by identity; two equal settings are
    # still two contexts.
    source = """
ctx = Decimal.Context(prec=4)
seen = {ctx: "four"}
seen.at(ctx).print()
seen.includes(Decimal.Context(prec=4)).print()
{Decimal.getcontext(): 1}.includes(Decimal.getcontext()).print()
"""
    assert _lines(source, capsys) == ["four", "False", "True"]


def test_rdivmod_answers_two_decimals() -> None:
    # No program reaches `__rdivmod__`: `Int.divmod` divides a Decimal itself
    # (and answers ints), so the reflected slot is driven directly here.
    answer = Decimal(Str("2.5")).__rdivmod__(Int(7))
    assert isinstance(answer, Tuple)
    q, r = answer
    assert (type(q), str(q), type(r), str(r)) == (Decimal, "2", Decimal, "2.0")
    assert Decimal(Str("2.5")).__rdivmod__(Str("7")) is NotImplemented


def test_a_signal_raised_without_a_condition_list_keeps_its_own_class() -> None:
    # CPython's C `decimal` raises a signal with the list of conditions it
    # reports; the pure-Python `_pydecimal` raises one with a sentence. No
    # program reaches the second shape, so the guard is driven directly.
    def divide() -> None:
        raise decimal.DivisionByZero("x / 0")

    with pytest.raises(mirror_of(decimal.DivisionByZero)) as exc_info:
        native_answer(divide)
    assert str(exc_info.value) == "division by zero"


@pytest.mark.parametrize(
    "comparison",
    ['Decimal("NaN") < 1', '1 < Decimal("NaN")', 'Decimal("sNaN") == Decimal(1)'],
)
def test_a_nan_compared_is_refused_in_poop_s_words(comparison: str) -> None:
    sentence = "InvalidOperation: the operation is invalid for these operands"
    with pytest.raises(ExecutionError, match=sentence):
        Interpreter().run_source(comparison)


def test_pow_refuses_a_modulus_that_is_no_number() -> None:
    assert "every operand is an int or a Decimal" in _refusal('Decimal(7).pow(2, "3")')
