import sys
import warnings
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.warnings_ import Warnings

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Iterator

# A hook a program would replace by assignment, the formatter it calls, and
# the call that takes a module's registry by hand.
_LEFT_OUT = {"showwarning", "formatwarning", "warn_explicit"}

_TREE = (
    "UserWarning",
    "DeprecationWarning",
    "PendingDeprecationWarning",
    "SyntaxWarning",
    "RuntimeWarning",
    "FutureWarning",
    "ImportWarning",
    "UnicodeWarning",
    "BytesWarning",
    "ResourceWarning",
    "EncodingWarning",
)


def _shown(  # noqa: PLR0913, PLR0917 — showwarning's own parameters
    message: Warning | str,
    category: type[Warning],
    filename: str,
    lineno: int,
    file: object = None,
    line: str | None = None,
) -> None:
    del file
    sys.stderr.write(warnings.formatwarning(message, category, filename, lineno, line))


@pytest.fixture(autouse=True)
def _filters(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    # A program's filters are the process's: each test starts from Python's
    # defaults and leaves them as it found them. pytest records every warning
    # itself, so the hook shows it on standard error as a program run does.
    with warnings.catch_warnings():
        warnings.resetwarnings()
        monkeypatch.setattr(warnings, "showwarning", _shown)
        yield


def _run(source: str, tmp_path: pathlib.Path) -> None:
    program = tmp_path / "prog.py"
    program.write_text(source)
    Interpreter().run_source(source, str(program))


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_warnings_mirrors_warnings_s_all_but_the_names_left_out() -> None:
    mirrored = {name for name in vars(Warnings) if is_message(name)}
    assert mirrored == set(warnings.__all__) - _LEFT_OUT


def test_warnings_is_named_warnings(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Warnings.name().print()", capsys) == "Warnings\n"


def test_warnings_has_no_instances() -> None:
    assert (
        "TypeError: Warnings has no instances — send its functions to the "
        'class, as in Warnings.warn("careful")'
    ) in _refusal("Warnings()")


def test_warnings_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("class Warnings:\n    pass\n")


@pytest.mark.parametrize("name", _TREE)
def test_the_warning_tree_is_mirrored_under_warning(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{name}.is_subclass(Warning).print()", capsys) == "True\n"


def test_warning_sits_under_exception(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Warning.is_subclass(Exception).print()", capsys) == "True\n"


def test_warn_names_the_program_s_line(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _run('(1).print()\nWarnings.warn("careful")\n', tmp_path)
    assert capsys.readouterr().err == (
        f'{tmp_path / "prog.py"}:2: UserWarning: careful\n  Warnings.warn("careful")\n'
    )


def test_warn_inside_a_block_names_the_block_s_line(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _run(
        'True.if_true(\n    lambda: Warnings.warn("in", RuntimeWarning)\n)\n', tmp_path
    )
    assert ":2: RuntimeWarning: in" in capsys.readouterr().err


def test_stacklevel_names_the_caller(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        "class Old:\n"
        "    def run(self):\n"
        '        Warnings.warn("use New", DeprecationWarning, 2)\n'
        "Old().run()\n"
    )
    _run(source, tmp_path)
    assert ":4: DeprecationWarning: use New" in capsys.readouterr().err


def test_a_program_s_deprecation_is_shown_as_a_script_s_is(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _run('Warnings.warn("old", DeprecationWarning)\n', tmp_path)
    assert "DeprecationWarning: old" in capsys.readouterr().err


def test_a_stacklevel_past_the_program_names_sys(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source('Warnings.warn("far", UserWarning, 99)')
    assert capsys.readouterr().err.startswith("<sys>:0: UserWarning: far")


def test_a_stacklevel_past_the_module_names_sys(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source('Warnings.warn("top", UserWarning, 2)')
    assert capsys.readouterr().err.startswith("<sys>:0: UserWarning: top")


def test_a_warning_instance_brings_its_class(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source('Warnings.warn(FutureWarning("soon"))')
    assert "FutureWarning: soon" in capsys.readouterr().err


def test_a_program_s_own_category(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source(
        'class Mine(UserWarning):\n    pass\nWarnings.warn("mine", Mine)\n'
    )
    assert ": Mine: mine" in capsys.readouterr().err


def test_error_raises_the_mirror(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'Warnings.simplefilter("error")\n'
        'Try(lambda: Warnings.warn("boom")).except_(\n'
        "    UserWarning, lambda e: e.kind().name().print()\n"
        ").run()\n"
    )
    assert _printed(source, capsys) == "UserWarning\n"


def test_an_uncaught_warning_error_is_reported() -> None:
    assert "UserWarning: boom" in _refusal(
        'Warnings.simplefilter("error")\nWarnings.warn("boom")\n'
    )


def test_a_filter_on_a_mirror_matches_python_s_own_warning() -> None:
    # A mirrored module warns with Python's own class, which is not a
    # subclass of the mirror a program names.
    Interpreter().run_source('Warnings.simplefilter("error", DeprecationWarning)')
    with pytest.raises(DeprecationWarning):
        warnings.warn("from a module", DeprecationWarning, stacklevel=1)


def test_ignore_drops_the_warning(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source('Warnings.simplefilter("ignore")\nWarnings.warn("hush")\n')
    assert capsys.readouterr().err == ""


def test_filterwarnings_matches_the_message(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'Warnings.filterwarnings("ignore", "hu.*")\n'
        'Warnings.warn("hush")\n'
        'Warnings.warn("loud")\n'
    )
    err = capsys.readouterr().err
    assert "hush" not in err
    assert "UserWarning: loud" in err


def test_filterwarnings_matches_the_program_as_main(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'Warnings.filterwarnings("ignore", module="__main__")\nWarnings.warn("hush")\n'
    )
    assert capsys.readouterr().err == ""


def test_filterwarnings_by_category(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source(
        'Warnings.filterwarnings("ignore", category=RuntimeWarning)\n'
        'Warnings.warn("hush", RuntimeWarning)\n'
        'Warnings.warn("loud")\n'
    )
    err = capsys.readouterr().err
    assert "hush" not in err
    assert "loud" in err


def test_a_filter_on_a_program_s_own_category(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "class Mine(UserWarning):\n    pass\n"
        'Warnings.filterwarnings("ignore", category=Mine)\n'
        'Warnings.warn("hush", Mine)\n'
        'Warnings.warn("loud")\n'
    )
    err = capsys.readouterr().err
    assert "hush" not in err
    assert "loud" in err


def test_resetwarnings_drops_the_program_s_filters(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'Warnings.simplefilter("ignore")\n'
        "Warnings.resetwarnings()\n"
        'Warnings.warn("back")\n'
    )
    assert "UserWarning: back" in capsys.readouterr().err


def test_catch_warnings_records(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "With(lambda: Warnings.catch_warnings(record=True, action='always'))"
        ".do(lambda log: [\n"
        '    Warnings.warn("kept", RuntimeWarning),\n'
        "    log.len().print(),\n"
        "    log.at(0).category.name().print(),\n"
        "    log.at(0).message.message().print(),\n"
        "    log.at(0).lineno.print(),\n"
        "    log.at(0).filename.print(),\n"
        "    log.at(0).line.is_none().print(),\n"
        "    log.at(0).print(),\n"
        "])\n"
    )
    assert _printed(source, capsys) == (
        "1\nRuntimeWarning\nkept\n2\n<string>\nTrue\n<string>:2: RuntimeWarning: kept\n"
    )
    assert capsys.readouterr().err == ""


def test_catch_warnings_restores_the_filters(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "With(lambda: Warnings.catch_warnings()).do(\n"
        '    lambda nothing: [nothing.is_none().print(), Warnings.simplefilter("ignore")]\n'
        ")\n"
        'Warnings.warn("after")\n'
    )
    out, err = capsys.readouterr()
    assert out == "True\n"
    assert "UserWarning: after" in err


def test_catch_warnings_takes_an_action(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "With(lambda: Warnings.catch_warnings(action='error', category=UserWarning))"
        ".do(lambda _: Try(lambda: Warnings.warn('x')).except_(\n"
        "    UserWarning, lambda e: e.message().print()).run())\n"
    )
    assert _printed(source, capsys) == "x\n"


def test_catch_warnings_does_not_swallow_a_failure() -> None:
    assert "ValueError: no" in _refusal(
        "With(lambda: Warnings.catch_warnings()).do(lambda _: ValueError.raise_('no'))"
    )


def test_catch_warnings_prints(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Warnings.catch_warnings().print()", capsys) == "<catch_warnings>\n"


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ("Warnings.warn(5)", "#warn's message must be a str or a Warning, got an int"),
        (
            'Warnings.warn("x", ValueError)',
            "#warn's category must be a Warning class, got the class ValueError",
        ),
        (
            'Warnings.warn("x", 5)',
            "#warn's category must be a Warning class, got an int",
        ),
        (
            'Warnings.warn("x", UserWarning, "a")',
            "#warn's stacklevel must be an int, got a str",
        ),
        ('Warnings.simplefilter("loud")', "invalid action: 'loud'"),
        ("Warnings.simplefilter(None)", "invalid action: ''"),
        (
            "Warnings.simplefilter(5)",
            "#simplefilter's action must be a str, got an int",
        ),
        (
            'Warnings.simplefilter("ignore", lineno=-1)',
            "#simplefilter's lineno must be 0 or more, got -1",
        ),
        (
            'Warnings.filterwarnings("ignore", 5)',
            "#filterwarnings's message must be a str, got an int",
        ),
        (
            'Warnings.filterwarnings("ignore", module=5)',
            "#filterwarnings's module must be a str, got an int",
        ),
        (
            "Warnings.catch_warnings(category=KeyError)",
            "#catch_warnings's category must be a Warning class, got the class KeyError",
        ),
        (
            "Warnings.catch_warnings(action='loud')",
            "invalid action: 'loud'",
        ),
    ],
)
def test_a_wrong_argument_is_refused_in_poop_s_words(
    source: str, sentence: str
) -> None:
    assert sentence in _refusal(source)


def test_deprecated_warns_at_the_caller_s_line(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _run(
        "class Old(Object):\n"
        '    total = Warnings.deprecated("use New.total")(lambda self: 3)\n'
        "\n"
        "\n"
        "Old().total().print()\n",
        tmp_path,
    )
    out, err = capsys.readouterr()
    assert out == "3\n"
    assert err == (
        f"{tmp_path / 'prog.py'}:5: DeprecationWarning: use New.total\n"
        "  Old().total().print()\n"
    )


def test_deprecated_takes_a_category_or_none(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "With(lambda: Warnings.catch_warnings(record=True)).do(lambda log: [\n"
        '    Warnings.simplefilter("always"),\n'
        '    Warnings.deprecated("soon", category=FutureWarning)(lambda: 1)(),\n'
        '    Warnings.deprecated("quiet", category=None)(lambda: 2)(),\n'
        "    log.len().print(),\n"
        "    log.at(0).category.print(),\n"
        "])\n"
    )
    assert _printed(source, capsys) == "1\nFutureWarning\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        ("Warnings.deprecated(5)", "#deprecated's message must be a str, got an int"),
        (
            'Warnings.deprecated("x", category=5)',
            "#deprecated's category must be a Warning class, got an int",
        ),
        (
            'Warnings.deprecated("x")(5)',
            "#deprecated's block expects a block or a method, got an int",
        ),
        (
            'Warnings.deprecated("x")(Object)',
            "#deprecated's block expects a block or a method, got the class object",
        ),
    ],
)
def test_deprecated_refusals(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)
