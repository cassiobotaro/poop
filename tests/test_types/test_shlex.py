import shlex

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.shlex_ import Shlex


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_shlex_mirrors_every_function_of_the_shlex_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    # The `shlex` lexer class is left out: `split` runs it to the end.
    mirrored = {name for name in vars(Shlex) if is_message(name)}
    assert mirrored == set(shlex.__all__) - {"shlex"}


def test_shlex_is_named_shlex(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Shlex.name().print()", capsys) == "Shlex\n"


def test_shlex_has_no_instances() -> None:
    assert (
        "TypeError: Shlex has no instances — send its functions to the class, "
        "as in Shlex.split(\"cp 'my file' dest\")"
    ) in _refusal("Shlex()")


def test_shlex_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Shlex = 1")


@pytest.mark.parametrize(
    ("send", "native"),
    [
        (
            """Shlex.split("cp 'my file.txt' \\"dest dir\\"/ # copy")""",
            shlex.split("cp 'my file.txt' \"dest dir\"/ # copy"),
        ),
        (
            'Shlex.split("cp a b # copy", comments=True)',
            shlex.split("cp a b # copy", comments=True),
        ),
        (
            """Shlex.split("a 'b c'", posix=False)""",
            shlex.split("a 'b c'", posix=False),
        ),
        ('Shlex.split("")', []),
    ],
)
def test_split_answers_a_list_of_strs(
    send: str, native: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.repr().print()", capsys) == f"{native!r}\n"


@pytest.mark.parametrize(
    ("send", "answer"),
    [
        ("""Shlex.quote("it's here")""", shlex.quote("it's here")),
        ('Shlex.quote("plain")', "plain"),
        ('Shlex.quote("")', "''"),
        ('Shlex.join(["rm", "-rf", "my dir"])', shlex.join(["rm", "-rf", "my dir"])),
        ('Shlex.join(("a", "b c"))', "a 'b c'"),
        ("Shlex.join([])", ""),
        (
            """Shlex.join(Shlex.split("echo 'a b' c"))""",
            shlex.join(shlex.split("echo 'a b' c")),
        ),
    ],
)
def test_quote_and_join_answer_what_shlex_answers(
    send: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{answer}\n"


@pytest.mark.parametrize(
    "send", ['Shlex.split("a")', 'Shlex.quote("a")', 'Shlex.join(["a"])']
)
def test_the_answers_are_poop_values(
    send: str, capsys: pytest.CaptureFixture[str]
) -> None:
    kind = "list" if "split" in send else "str"
    source = f"{send}.class_name().print()"
    assert _printed(source, capsys) == f"{kind}\n"


def test_a_split_word_is_a_str(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Shlex.split("a b").at(0).class_name().print()'
    assert _printed(source, capsys) == "str\n"


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ('Shlex.split("a \'b")', "ValueError: No closing quotation"),
        ('Shlex.split("a \\\\")', "ValueError: No escaped character"),
        ("Shlex.split(None)", "TypeError: #split expects a str, got a NoneType"),
        ('Shlex.split(b"a")', "TypeError: #split expects a str, got a bytes"),
        (
            'Shlex.split("a", comments="yes")',
            "TypeError: #split's comments must be a bool, got a str",
        ),
        (
            'Shlex.split("a", posix="yes")',
            "TypeError: #split's posix must be a bool, got a str",
        ),
        ("Shlex.quote(5)", "TypeError: #quote expects a str, got an int"),
        ("Shlex.join(5)", "TypeError: #join expects a collection, got an int"),
        (
            'Shlex.join(["a", 1])',
            "TypeError: #join's split_command must hold strs, got an int",
        ),
    ],
)
def test_a_refusal_names_the_message(send: str, refusal: str) -> None:
    assert refusal in _refusal(send)
