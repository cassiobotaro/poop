import getpass
import io
import sys

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.getpass_ import Getpass


@pytest.fixture
def _no_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    # A test has no terminal to read from, and a CI runner may still open
    # `/dev/tty`: the fallback is what `getpass` reaches without one.
    monkeypatch.setattr(getpass, "getpass", getpass.fallback_getpass)


def _typed(monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO(text))


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_getpass_mirrors_every_name_of_getpass_s_all() -> None:
    mirrored = {name for name in vars(Getpass) if is_message(name)}
    assert mirrored | {"GetPassWarning"} == set(getpass.__all__)
    assert Getpass.GetPassWarning.__name__ == "GetPassWarning"


def test_getpass_is_named_getpass(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Getpass.name().print()", capsys) == "Getpass\n"


def test_getpass_has_no_instances() -> None:
    assert (
        "TypeError: Getpass has no instances — send its functions to the "
        "class, as in Getpass.getuser()"
    ) in _refusal("Getpass()")


def test_getpass_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Getpass = 1")


@pytest.mark.usefixtures("_no_terminal")
def test_getpass_answers_the_line_typed(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _typed(monkeypatch, "s3cret\n")
    assert _printed("Getpass.getpass().upper().print()", capsys) == "S3CRET\n"
    assert capsys.readouterr().err == ""


@pytest.mark.usefixtures("_no_terminal")
def test_getpass_writes_its_prompt_to_the_stream(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _typed(monkeypatch, "abc\n")
    source = """
out = Io.StringIO()
Getpass.getpass("PIN: ", out).print()
out.getvalue().print()
"""
    assert _printed(source, capsys) == (
        "abc\nWarning: Password input may be echoed.\nPIN: \n"
    )


@pytest.mark.usefixtures("_no_terminal")
def test_getpass_without_a_terminal_warns_in_one_line(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _typed(monkeypatch, "x\n")
    Interpreter().run_source('Getpass.getpass("Senha: ", None, echo_char=None)')
    assert capsys.readouterr().err == (
        "Warning: Password input may be echoed.\nSenha: "
    )


@pytest.mark.usefixtures("_no_terminal")
def test_getpass_at_the_end_of_input_raises_eoferror(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _typed(monkeypatch, "")
    assert "EOFError: there is no more input to read" in _refusal("Getpass.getpass()")


def test_getuser_answers_the_login_name(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("LOGNAME", "ana")
    assert _printed("Getpass.getuser().print()", capsys) == "ana\n"


def test_getuser_with_no_user_raises_oserror(monkeypatch: pytest.MonkeyPatch) -> None:
    def no_user() -> str:
        raise OSError("No username set in the environment")

    monkeypatch.setattr(getpass, "getuser", no_user)
    assert "OSError: No username set in the environment" in _refusal(
        "Getpass.getuser()"
    )


@pytest.mark.usefixtures("_no_terminal")
def test_a_bad_echo_char_is_refused_as_python_refuses_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _typed(monkeypatch, "x\n")
    assert (
        "ValueError: 'echo_char' must be a single printable ASCII character, got: 'ab'"
    ) in _refusal('Getpass.getpass(echo_char="ab")')


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Getpass.getpass(5)", "#getpass's prompt must be a str, got an int"),
        (
            'Getpass.getpass("p", "x")',
            "#getpass's stream must be a File opened as text, got a str",
        ),
        (
            'Getpass.getpass("p", Io.BytesIO())',
            "#getpass's stream must be a File opened as text, got a BytesIO",
        ),
        (
            'Getpass.getpass("p", echo_char=1)',
            "#getpass's echo_char must be a str, got an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)


def test_getpasswarning_sits_under_userwarning(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _printed("Getpass.GetPassWarning.is_subclass(UserWarning).print()", capsys)
        == "True\n"
    )
