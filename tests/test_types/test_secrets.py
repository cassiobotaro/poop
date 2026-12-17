import secrets

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.secrets_ import Secrets


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_secrets_mirrors_every_function_of_the_secrets_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    # `SystemRandom` is `random`'s class, written `Random.SystemRandom()` (ADR 295).
    mirrored = {name for name in vars(Secrets) if is_message(name)}
    expected = set(secrets.__all__) - {"SystemRandom"} | {"DEFAULT_ENTROPY"}
    assert mirrored == expected


def test_secrets_is_named_secrets(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Secrets.name().print()", capsys) == "Secrets\n"


def test_secrets_has_no_instances() -> None:
    assert (
        "TypeError: Secrets has no instances — send its functions to the class, "
        "as in Secrets.token_hex(16)"
    ) in _refusal("Secrets()")


def test_secrets_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Secrets = 1")


def test_default_entropy_is_an_int_attribute(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "Secrets.DEFAULT_ENTROPY.print()\nSecrets.DEFAULT_ENTROPY.class_name().print()"
    )
    assert _printed(source, capsys) == f"{secrets.DEFAULT_ENTROPY}\nint\n"


@pytest.mark.parametrize(
    ("send", "answer"),
    [
        ("Secrets.token_hex(16).len()", "32"),
        ("Secrets.token_hex().len()", "64"),
        ("Secrets.token_bytes(8).len()", "8"),
        ("Secrets.token_bytes().len()", "32"),
        ("Secrets.token_bytes(None).len()", "32"),
        ("Secrets.token_urlsafe(16).len()", "22"),
        ("Secrets.token_urlsafe().len()", "43"),
        ("Secrets.token_hex(0)", ""),
        ("Secrets.randbelow(1)", "0"),
        ("Secrets.randbits(0)", "0"),
        ('Secrets.choice(["only"])', "only"),
        ('Secrets.choice("a")', "a"),
        ("Secrets.choice(range(5, 6))", "5"),
        ('Secrets.compare_digest("abc", "abc")', "True"),
        ('Secrets.compare_digest("abc", "abd")', "False"),
        ('Secrets.compare_digest(b"a", bytearray(b"a"))', "True"),
    ],
)
def test_a_function_answers_what_secrets_answers(
    send: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{answer}\n"


@pytest.mark.parametrize(
    ("send", "kind"),
    [
        ("Secrets.token_bytes(4)", "bytes"),
        ("Secrets.token_hex(4)", "str"),
        ("Secrets.token_urlsafe(4)", "str"),
        ("Secrets.randbelow(10)", "int"),
        ("Secrets.randbits(8)", "int"),
        ('Secrets.compare_digest("a", "a")', "bool"),
    ],
)
def test_the_answers_are_poop_values(
    send: str, kind: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.class_name().print()", capsys) == f"{kind}\n"


def test_a_hex_token_is_hex(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Secrets.token_hex(8).strip("0123456789abcdef").print()'
    assert _printed(source, capsys) == "\n"


def test_randbelow_stays_below_its_bound(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "range(50).map(lambda _: Secrets.randbelow(3)).all(lambda n: n < 3).print()"
    )
    assert _printed(source, capsys) == "True\n"


def test_the_element_chosen_is_the_one_the_list_holds(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "box = [1]\nSecrets.choice([box]).is_identical(box).print()"
    assert _printed(source, capsys) == "True\n"


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ('Secrets.token_hex("16")', "#token_hex's nbytes must be an int, got a str"),
        ("Secrets.token_bytes(1.5)", "#token_bytes's nbytes must be an int"),
        (
            "Secrets.randbelow(None)",
            "#randbelow's exclusive_upper_bound must be an int",
        ),
        ('Secrets.randbits("8")', "#randbits's k must be an int, got a str"),
        ("Secrets.choice({1, 2})", "#choice expects a sequence, got a set"),
        (
            'Secrets.compare_digest("a", b"a")',
            "#compare_digest expects two strs or two bytes, got a str and a bytes",
        ),
        (
            "Secrets.compare_digest(1, 1)",
            "#compare_digest expects two strs or two bytes, got an int and an int",
        ),
        (
            'Secrets.compare_digest("é", "é")',
            "#compare_digest compares ASCII strs only",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, refusal: str) -> None:
    assert refusal in _refusal(send)
    assert "TypeError" in _refusal(send)


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ("Secrets.token_hex(-1)", "#token_hex's nbytes must be non-negative, got -1"),
        ("Secrets.token_bytes(-2)", "#token_bytes's nbytes must be non-negative"),
        ("Secrets.token_urlsafe(-3)", "#token_urlsafe's nbytes must be non-negative"),
        ("Secrets.randbits(-1)", "#randbits's k must be non-negative, got -1"),
        (
            "Secrets.randbelow(0)",
            "#randbelow's exclusive_upper_bound must be positive, got 0",
        ),
    ],
)
def test_a_wrong_value_names_the_message(send: str, refusal: str) -> None:
    assert f"ValueError: {refusal}" in _refusal(send)


def test_an_empty_choice_keeps_random_s_sentence(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "Try(lambda: Secrets.choice([]))"
        ".except_(IndexError, lambda e: e.message().print()).run()"
    )
    assert _printed(source, capsys) == "Cannot choose from an empty sequence\n"
