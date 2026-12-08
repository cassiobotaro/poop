import re
import textwrap

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.text_wrapper import _DEFAULTS
from poop.types.textwrap_ import Textwrap

_TEXT = "The quick brown fox jumps over the lazy dog."


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_textwrap_mirrors_every_name_of_the_textwrap_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    mirrored = {name for name in vars(Textwrap) if is_message(name)}
    assert mirrored == set(textwrap.__all__)


def test_text_wrapper_answers_every_setting_of_python_s() -> None:
    # A setting a later Python adds fails here rather than going unmirrored.
    native = vars(textwrap.TextWrapper(max_lines=1))
    assert set(_DEFAULTS) == {name for name in native if is_message(name)}
    assert set(_DEFAULTS) <= set(vars(Textwrap.TextWrapper))


def test_textwrap_is_named_textwrap(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Textwrap.name().print()", capsys) == "Textwrap\n"


def test_textwrap_has_no_instances() -> None:
    assert (
        "TypeError: Textwrap has no instances — send its functions to the "
        'class, as in Textwrap.fill("some text", width=40)'
    ) in _refusal("Textwrap()")


def test_textwrap_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Textwrap = 1")


@pytest.mark.parametrize(
    ("send", "expected"),
    [
        (f'Textwrap.wrap("{_TEXT}", 20)', textwrap.wrap(_TEXT, 20)),
        (f'Textwrap.wrap("{_TEXT}")', textwrap.wrap(_TEXT)),
        (
            f'Textwrap.wrap("{_TEXT}", width=15, max_lines=2, placeholder="…")',
            textwrap.wrap(_TEXT, width=15, max_lines=2, placeholder="…"),
        ),
        (f'Textwrap.fill("{_TEXT}", 20)', textwrap.fill(_TEXT, 20)),
        (
            f'Textwrap.fill("{_TEXT}", 20, initial_indent="* ", '
            'subsequent_indent="  ")',
            textwrap.fill(_TEXT, 20, initial_indent="* ", subsequent_indent="  "),
        ),
        (
            'Textwrap.fill("a\\tb", expand_tabs=False, replace_whitespace=False)',
            textwrap.fill("a\tb", expand_tabs=False, replace_whitespace=False),
        ),
        (
            'Textwrap.fill("a\\tb", tabsize=4, replace_whitespace=False)',
            textwrap.fill("a\tb", tabsize=4, replace_whitespace=False),
        ),
        (
            'Textwrap.fill("Hi there. Bye.", fix_sentence_endings=True)',
            textwrap.fill("Hi there. Bye.", fix_sentence_endings=True),
        ),
        (
            'Textwrap.fill("abcdefghij", 4, break_long_words=False)',
            textwrap.fill("abcdefghij", 4, break_long_words=False),
        ),
        (
            'Textwrap.fill("well-known", 6, break_on_hyphens=False)',
            textwrap.fill("well-known", 6, break_on_hyphens=False),
        ),
        (
            'Textwrap.wrap("  a  ", drop_whitespace=False)',
            textwrap.wrap("  a  ", drop_whitespace=False),
        ),
        (f'Textwrap.shorten("{_TEXT}", 20)', textwrap.shorten(_TEXT, 20)),
        (
            f'Textwrap.shorten("{_TEXT}", width=20, placeholder="...")',
            textwrap.shorten(_TEXT, width=20, placeholder="..."),
        ),
        ('Textwrap.dedent("    a\\n      b\\n")', textwrap.dedent("    a\n      b\n")),
        ('Textwrap.indent("a\\n\\nb\\n", "> ")', textwrap.indent("a\n\nb\n", "> ")),
        (
            'Textwrap.indent("a\\nb\\n", "> ", lambda line: line.startswith("b"))',
            textwrap.indent("a\nb\n", "> ", lambda line: line.startswith("b")),
        ),
    ],
)
def test_a_function_answers_what_textwrap_answers(
    send: str, expected: object, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).repr().print()", capsys) == f"{expected!r}\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Textwrap.wrap("a b").class_name()', "list"),
        ('Textwrap.wrap("a b").at(0).class_name()', "str"),
        ('Textwrap.fill("a b").class_name()', "str"),
    ],
)
def test_the_answers_are_poop_values(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_a_text_wrapper_wraps_with_its_settings(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = f"""
w = Textwrap.TextWrapper(width=20, initial_indent="- ", max_lines=2)
w.wrap("{_TEXT}").repr().print()
w.fill("{_TEXT}").repr().print()
w.class_name().print()
w.repr().print()
Textwrap.TextWrapper(30).width.print()
Textwrap.TextWrapper().repr().print()
"""
    wrapper = textwrap.TextWrapper(width=20, initial_indent="- ", max_lines=2)
    assert _printed(source, capsys) == (
        f"{wrapper.wrap(_TEXT)!r}\n{wrapper.fill(_TEXT)!r}\nTextWrapper\n"
        "TextWrapper(width=20, initial_indent='- ', max_lines=2)\n"
        "30\nTextWrapper(width=70)\n"
    )


@pytest.mark.parametrize(
    ("setting", "printed"),
    [
        ("width", "70"),
        ("initial_indent", ""),
        ("subsequent_indent", ""),
        ("expand_tabs", "True"),
        ("replace_whitespace", "True"),
        ("fix_sentence_endings", "False"),
        ("break_long_words", "True"),
        ("drop_whitespace", "True"),
        ("break_on_hyphens", "True"),
        ("tabsize", "8"),
        ("max_lines", "None"),
        ("placeholder", " [...]"),
    ],
)
def test_a_setting_is_an_attribute(
    setting: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"Textwrap.TextWrapper().{setting}.print()"
    assert _printed(source, capsys) == f"{printed}\n"


def test_a_setting_written_is_answered(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
w = Textwrap.TextWrapper(
    5, "a", "b", False, False, True, False, False, False, 2,
    max_lines=3, placeholder="~",
)
[w.width, w.initial_indent, w.subsequent_indent, w.expand_tabs,
 w.replace_whitespace, w.fix_sentence_endings, w.break_long_words,
 w.drop_whitespace, w.break_on_hyphens, w.tabsize, w.max_lines,
 w.placeholder].repr().print()
"""
    assert _printed(source, capsys) == (
        "[5, 'a', 'b', False, False, True, False, False, False, 2, 3, '~']\n"
    )


def test_a_setting_is_assigned_as_in_python(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
w = Textwrap.TextWrapper(width=20, max_lines=2)
w.width = 3
w.max_lines = None
w.placeholder = None
w.initial_indent = ">"
w.break_on_hyphens = False
[w.width, w.max_lines, w.placeholder, w.initial_indent, w.break_on_hyphens].repr().print()
w.wrap("aa bb").repr().print()
"""
    assert _printed(source, capsys) == (
        "[3, None, ' [...]', '>', False]\n['>aa', 'bb']\n"
    )


@pytest.mark.parametrize(
    ("assignment", "refusal"),
    [
        ('w.width = "x"', "TypeError: #TextWrapper's width must be an int, got a str"),
        ("w.tabsize = None", "TypeError: #TextWrapper's tabsize must be an int"),
        ("w.placeholder = 1", "TypeError: #TextWrapper's placeholder must be a str"),
    ],
)
def test_an_assigned_setting_is_guarded(assignment: str, refusal: str) -> None:
    with pytest.raises(ExecutionError, match=re.escape(refusal)):
        Interpreter().run_source(f"w = Textwrap.TextWrapper()\n{assignment}")


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ("Textwrap.wrap(5)", "TypeError: #wrap expects a str, got an int"),
        ("Textwrap.fill(None)", "TypeError: #fill expects a str, got a NoneType"),
        ('Textwrap.dedent(b"a")', "TypeError: #dedent expects a str, got a bytes"),
        (
            'Textwrap.wrap("a", "x")',
            "TypeError: #wrap's width must be an int, got a str",
        ),
        (
            'Textwrap.fill("a", initial_indent=1)',
            "TypeError: #fill's initial_indent must be a str, got an int",
        ),
        (
            'Textwrap.shorten("a", None)',
            "TypeError: #shorten's width must be an int, got a NoneType",
        ),
        ('Textwrap.indent(1, "-")', "TypeError: #indent expects a str, got an int"),
        (
            'Textwrap.indent("a", 5)',
            "TypeError: #indent's prefix must be a str, got an int",
        ),
        (
            'Textwrap.indent("a", "-", 5)',
            "TypeError: #indent expects a block, got an int — "
            "write .indent(lambda line: …)",
        ),
        (
            'Textwrap.fill("a", tab_size=4)',
            "TypeError: #fill has no setting named tab_size",
        ),
        (
            'Textwrap.shorten("a", 9, max_lines=2)',
            "TypeError: #shorten takes no max_lines — it answers one line",
        ),
        (
            "Textwrap.TextWrapper(tabsize=1.5)",
            "TypeError: #TextWrapper's tabsize must be an int, got a float",
        ),
        (
            'Textwrap.TextWrapper().wrap(["a"])',
            "TypeError: #wrap expects a str, got a list",
        ),
        (
            "Textwrap.TextWrapper().fill(1)",
            "TypeError: #fill expects a str, got an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, refusal: str) -> None:
    assert refusal in _refusal(send)


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ('Textwrap.wrap("a", 0)', "ValueError: invalid width 0 (must be > 0)"),
        (
            'Textwrap.shorten("a b c", 2)',
            "ValueError: placeholder too large for max width",
        ),
        (
            'Textwrap.TextWrapper(0).fill("a")',
            "ValueError: invalid width 0 (must be > 0)",
        ),
    ],
)
def test_a_wrong_value_keeps_textwrap_s_sentence(send: str, refusal: str) -> None:
    assert refusal in _refusal(send)


def test_a_wrong_value_is_caught_as_value_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Try(lambda: Textwrap.wrap("a", 0))'
        ".except_(ValueError, lambda e: e.message().print()).run()"
    )
    assert _printed(source, capsys) == "invalid width 0 (must be > 0)\n"
