import colorsys

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.colorsys_ import Colorsys


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_colorsys_mirrors_every_name_of_the_colorsys_module() -> None:
    # A later Python's new conversion fails here rather than going unmirrored.
    mirrored = {name for name in vars(Colorsys) if is_message(name)}
    assert mirrored == set(colorsys.__all__)


def test_colorsys_is_named_colorsys(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Colorsys.name().print()", capsys) == "Colorsys\n"


def test_colorsys_has_no_instances() -> None:
    assert (
        "TypeError: Colorsys has no instances — send its functions to the "
        "class, as in Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)"
    ) in _refusal("Colorsys()")


def test_colorsys_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Colorsys = 1")


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("rgb_to_yiq", (1.0, 0.5, 0.25)),
        ("yiq_to_rgb", (0.5, 0.25, -0.1)),
        ("rgb_to_hls", (1.0, 0.5, 0.0)),
        ("hls_to_rgb", (0.6, 0.4, 0.8)),
        ("rgb_to_hsv", (0.2, 0.4, 0.6)),
        ("hsv_to_rgb", (0.3, 0.5, 0.9)),
        ("rgb_to_hsv", (1, 0, 0)),
        ("hsv_to_rgb", (0, 0, 1)),
        ("hls_to_rgb", (0, 0.5, 1)),
        ("rgb_to_hls", (True, False, False)),
    ],
)
def test_a_conversion_answers_what_colorsys_answers(
    name: str, args: tuple[float, ...], capsys: pytest.CaptureFixture[str]
) -> None:
    send = f"Colorsys.{name}({', '.join(map(repr, args))}).repr().print()"
    native = getattr(colorsys, name)(*args)
    assert _printed(send, capsys) == f"{native!r}\n"


def test_a_conversion_answers_a_tuple(capsys: pytest.CaptureFixture[str]) -> None:
    source = "Colorsys.rgb_to_hsv(1, 0, 0).class_name().print()"
    assert _printed(source, capsys) == "tuple\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            'Colorsys.rgb_to_hsv("1", 0, 0)',
            "#rgb_to_hsv expects a real number, got a str",
        ),
        (
            "Colorsys.hls_to_rgb(0, None, 1)",
            "#hls_to_rgb expects a real number, got a NoneType",
        ),
        (
            "Colorsys.yiq_to_rgb(1, 0, 1j)",
            "#yiq_to_rgb expects a real number, got a complex",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f"Try(lambda: {send}).except_(TypeError, lambda e: e.message().print()).run()"
    )
    assert _printed(source, capsys) == f"{sentence}\n"


@pytest.mark.parametrize(
    ("send", "answer"),
    [
        ("Colorsys.rgb_to_hsv(F, F, F)", "(0.0, 0.0, Fraction(1, 2))"),
        ("Colorsys.rgb_to_hsv(Decimal(1), 1, 1)", "(0.0, 0.0, Decimal('1'))"),
    ],
)
def test_a_decimal_and_a_fraction_are_real_numbers(
    send: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(f"F = Fraction(1, 2)\n{send}.repr().print()")
    assert capsys.readouterr().out == f"{answer}\n"


def test_a_decimal_colorsys_scales_is_refused_as_pythons() -> None:
    assert "#rgb_to_hsv cannot compute a Decimal with a float" in _refusal(
        "Colorsys.rgb_to_hsv(Decimal(1), 0, 0)"
    )
