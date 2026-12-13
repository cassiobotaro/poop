import pprint

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.pprint_ import Pprint, PrettyPrinter

_DATA = {
    "name": "poop",
    "tags": ["smalltalk", "python", "messages"] * 3,
    "version": (1, 2),
    "ok": True,
    "none": None,
    "n": 1234567,
    "ratio": 0.5,
    "raw": b"x",
    "set": {3, 1, 2},
    "frozen": frozenset({1}),
}


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_pprint_mirrors_every_name_of_the_pprint_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    mirrored = {name for name in vars(Pprint) if is_message(name)}
    assert mirrored == set(pprint.__all__)


def test_the_printer_answers_python_s_methods_but_format() -> None:
    # `format` is `object`'s substitute for the builtin on every POOP value.
    native = {n for n in vars(pprint.PrettyPrinter) if not n.startswith("_")}
    assert {n for n in vars(PrettyPrinter) if is_message(n)} == native - {"format"}


def test_pprint_is_named_pprint(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Pprint.name().print()", capsys) == "Pprint\n"


def test_pprint_has_no_instances() -> None:
    assert (
        "TypeError: Pprint has no instances — send its functions to the class, "
        "as in Pprint.pprint(data, width=40)"
    ) in _refusal("Pprint()")


def test_pprint_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Pprint = 1")


@pytest.mark.parametrize(
    "settings",
    [
        "",
        ", width=40",
        ", indent=4, width=30",
        ", depth=1",
        ", compact=True, width=30",
        ", sort_dicts=False",
        ", underscore_numbers=True",
        ", expand=True",
    ],
)
def test_pprint_prints_what_python_s_prints(
    settings: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"Pprint.pprint({_DATA!r}{settings})"
    native = eval(f"pprint.pformat(_DATA{settings})")  # noqa: S307 — the settings above
    assert _printed(source, capsys) == f"{native}\n"


@pytest.mark.parametrize(
    ("send", "native"),
    [
        (f"Pprint.pformat({_DATA!r}, width=30)", pprint.pformat(_DATA, width=30)),
        (f"Pprint.saferepr({_DATA!r})", pprint.saferepr(_DATA)),
        (
            f"Pprint.PrettyPrinter(indent=2, width=20).pformat({_DATA!r})",
            pprint.PrettyPrinter(indent=2, width=20).pformat(_DATA),
        ),
    ],
)
def test_a_text_answer_is_python_s(
    send: str, native: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{native}\n"


def test_pp_keeps_the_dict_s_order(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Pprint.pp({"b": 1, "a": [1] * 30}, width=20)'
    expected = pprint.pformat({"b": 1, "a": [1] * 30}, width=20, sort_dicts=False)
    assert _printed(source, capsys) == f"{expected}\n"


def test_a_printer_prints(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Pprint.PrettyPrinter(width=10).pprint(["alpha", "beta"])'
    assert _printed(source, capsys) == "['alpha',\n 'beta']\n"


def test_a_poop_value_is_shown_as_poop_shows_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class P(Object):\n"
        "    pass\n"
        'xs = [P(), Decimal("1.5"), Fraction(1, 3), range(3), bytearray(b"x"), 1j]\n'
        "Pprint.pprint(xs)\n"
        "xs.repr().print()"
    )
    line = "[<P>, Decimal('1.5'), Fraction(1, 3), range(0, 3), bytearray(b'x'), 1j]"
    assert _printed(source, capsys) == f"{line}\n{line}\n"


def test_a_frozendict_is_laid_out(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Pprint.pformat(frozendict({"a": 1})).print()'
    assert _printed(source, capsys) == "frozendict({'a': 1})\n"


def test_a_cycle_is_the_ellipsis_repr_shows(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "xs = [1]\n"
        "xs.append(xs)\n"
        "d = {}\n"
        'd.at_put("me", d)\n'
        "Pprint.pprint(xs)\n"
        "Pprint.pprint(d)\n"
        "Pprint.saferepr(xs).print()\n"
        "Pprint.isrecursive(xs).print()\n"
        "Pprint.PrettyPrinter().isrecursive(d).print()\n"
        "Pprint.isrecursive([xs]).print()\n"
        "Pprint.isrecursive((1, 2)).print()"
    )
    assert _printed(source, capsys) == (
        "[1, [...]]\n{'me': {...}}\n[1, [...]]\nTrue\nTrue\nTrue\nFalse\n"
    )


def test_a_shared_value_is_not_a_cycle(capsys: pytest.CaptureFixture[str]) -> None:
    source = "xs = [1]\nPprint.pprint([xs, xs])\nPprint.isrecursive([xs, xs]).print()"
    assert _printed(source, capsys) == "[[1], [1]]\nFalse\n"


@pytest.mark.parametrize(
    ("value", "answer"),
    [
        ('[1, "a", (None, True), {"k": 1.5}]', "True"),
        ("[Object()]", "False"),
    ],
)
def test_isreadable(
    value: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f"Pprint.isreadable({value}).print()\n"
        f"Pprint.PrettyPrinter().isreadable({value}).print()"
    )
    assert _printed(source, capsys) == f"{answer}\n{answer}\n"


@pytest.mark.parametrize(
    ("send", "kind"),
    [
        ("Pprint.pformat(1)", "str"),
        ("Pprint.saferepr(1)", "str"),
        ("Pprint.isreadable(1)", "bool"),
        ("Pprint.pprint(1)", "NoneType"),
        ("Pprint.pp(1)", "NoneType"),
        ("Pprint.PrettyPrinter()", "PrettyPrinter"),
        ("Pprint.PrettyPrinter().pprint(1)", "NoneType"),
    ],
)
def test_the_answers_are_poop_values(
    send: str, kind: str, capsys: pytest.CaptureFixture[str]
) -> None:
    printed = _printed(f"{send}.class_name().print()", capsys)
    assert printed.splitlines()[-1] == kind


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        (
            'Pprint.pformat(1, width="x")',
            "TypeError: #pformat's width must be an int, got a str",
        ),
        (
            "Pprint.pprint(1, compact='yes')",
            "TypeError: #pprint's compact must be a bool, got a str",
        ),
        (
            "Pprint.pformat(1, indent=-1)",
            "ValueError: #pformat's indent must be >= 0",
        ),
        ("Pprint.pformat(1, depth=0)", "ValueError: #pformat's depth must be > 0"),
        (
            "Pprint.pprint(1, [])",
            "TypeError: #pprint's stream must be none, got a list — "
            "it prints to the console, as print does",
        ),
        (
            "Pprint.PrettyPrinter(stream=1)",
            "TypeError: #PrettyPrinter's stream must be none, got an int",
        ),
        (
            "Pprint.PrettyPrinter(width=0)",
            "ValueError: #PrettyPrinter's width must be != 0",
        ),
    ],
)
def test_a_refusal_names_the_message(send: str, refusal: str) -> None:
    assert refusal in _refusal(send)
