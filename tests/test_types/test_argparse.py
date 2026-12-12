import argparse
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types.argparse_ import Argparse
from poop.types.exceptions import PoopExcMeta

if TYPE_CHECKING:
    import pathlib

# Every name of `argparse.__all__` that `Argparse` does not answer, each for a
# reason ADR 182 gives.
_LEFT_OUT = {
    # A program's own `Action` subclass is left for a later change.
    "Action",
    # Opens files behind the program's back; deprecated since Python 3.14.
    "FileType",
}


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(
    send: str, capsys: pytest.CaptureFixture[str], kind: str = "TypeError"
) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


_GREET = (
    'p = Argparse.ArgumentParser(prog="greet", description="Greets people.")\n'
    'p.add_argument("name", help="who to greet")\n'
    'p.add_argument("-n", "--times", type=int, default=1)\n'
    'p.add_argument("--shout", action="store_true")\n'
)


def test_argparse_mirrors_every_name_of_the_argparse_module_but_the_ones_left_out() -> (
    None
):
    answered = {name for name in argparse.__all__ if name in vars(Argparse)}
    assert answered | _LEFT_OUT == set(argparse.__all__)
    assert not answered & _LEFT_OUT


def test_argparse_has_no_instances() -> None:
    assert (
        "TypeError: Argparse has no instances — build a parser from it, "
        'as in Argparse.ArgumentParser(prog="app")'
    ) in _refusal("Argparse()")


def test_the_constants_are_attributes(capsys: pytest.CaptureFixture[str]) -> None:
    source = "[Argparse.OPTIONAL, Argparse.ZERO_OR_MORE, Argparse.ONE_OR_MORE].print()"
    assert _printed(source, capsys) == "? * +\n"


def test_parse_args_answers_a_namespace_of_attributes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _GREET + (
        'args = p.parse_args(["ana", "-n", "2", "--shout"])\n'
        "args.print()\n"
        "(args.times + 1).print()\n"
        "args.name.upper().print()\n"
        "args.times = 5\n"
        "args.times.print()\n"
    )
    assert _printed(source, capsys) == (
        "Namespace(name='ana', times=2, shout=True)\n3\nANA\n5\n"
    )


def test_a_namespace_is_built_and_compared(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'n = Argparse.Namespace(a=1, b="x")\n'
        "n.b.print()\n"
        '(n == Argparse.Namespace(a=1, b="x")).print()\n'
        "Try(lambda: n.c).except_(AttributeError, lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == ("x\nTrue\nNamespace has no argument named c\n")


def test_a_type_is_a_block_or_a_class(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "p = Argparse.ArgumentParser()\n"
        'p.add_argument("n", type=lambda s: int(s) * 2)\n'
        'p.add_argument("--ratio", type=float)\n'
        'p.add_argument("--where", type=Path)\n'
        'args = p.parse_args(["21", "--ratio", "0.5", "--where", "a/b.txt"])\n'
        "args.n.print()\n"
        "args.ratio.print()\n"
        "args.where.name.print()\n"
    )
    assert _printed(source, capsys) == "42\n0.5\nb.txt\n"


def test_nargs_choices_and_defaults(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "p = Argparse.ArgumentParser()\n"
        'p.add_argument("files", nargs="+")\n'
        'p.add_argument("--mode", choices=["fast", "slow"], default="fast")\n'
        'p.add_argument("--color", action=Argparse.BooleanOptionalAction, default=True)\n'
        "p.set_defaults(verbose=False)\n"
        'args = p.parse_args(["a", "b", "--no-color"])\n'
        "args.files.print()\n"
        "args.mode.print()\n"
        "args.color.print()\n"
        "args.verbose.print()\n"
        'p.get_default("mode").print()\n'
    )
    assert _printed(source, capsys) == "a b\nfast\nFalse\nFalse\nfast\n"


def test_add_argument_answers_its_action(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "p = Argparse.ArgumentParser()\n"
        'a = p.add_argument("-n", "--times", type=int, default=1, help="how often")\n'
        "a.dest.print()\n"
        "a.option_strings.print()\n"
        "a.default.print()\n"
        "a.help.print()\n"
        "a.required.print()\n"
    )
    assert _printed(source, capsys) == "times\n-n --times\n1\nhow often\nFalse\n"


def test_groups_and_subcommands(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'p = Argparse.ArgumentParser(prog="tool")\n'
        'out = p.add_argument_group("output")\n'
        'out.add_argument("--quiet", action="store_true")\n'
        "either = p.add_mutually_exclusive_group()\n"
        'either.add_argument("--json", action="store_true")\n'
        'either.add_argument("--csv", action="store_true")\n'
        'sub = p.add_subparsers(dest="command", required=True)\n'
        'add = sub.add_parser("add", help="adds")\n'
        'add.add_argument("x", type=int)\n'
        'args = p.parse_args(["--quiet", "add", "3"])\n'
        "args.command.print()\n"
        "args.x.print()\n"
        "args.quiet.print()\n"
        "out.title.print()\n"
        "sub.choices.print()\n"
    )
    assert _printed(source, capsys) == "add\n3\nTrue\noutput\nadd\n"


def test_parse_known_args_answers_the_rest(capsys: pytest.CaptureFixture[str]) -> None:
    source = _GREET + (
        'pair = p.parse_known_args(["ana", "--extra", "1"])\n'
        "pair.at(0).name.print()\n"
        "pair.at(1).print()\n"
    )
    assert _printed(source, capsys) == "ana\n--extra 1\n"


def test_the_help_is_argparses(capsys: pytest.CaptureFixture[str]) -> None:
    source = _GREET + "p.format_usage().print()\np.format_help().print()\n"
    printed = _printed(source, capsys)
    assert printed.startswith(
        "usage: greet [-h] [-n TIMES] [--shout] name\n\nusage: greet"
    )
    assert "Greets people." in printed
    assert "who to greet" in printed


def test_a_parse_error_is_raised_when_exit_on_error_is_off(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "p = Argparse.ArgumentParser(exit_on_error=False)\n"
        'p.add_argument("n", type=int)\n'
        'Try(lambda: p.parse_args(["x"])).except_(Argparse.ArgumentError, '
        "lambda e: e.message().print()).run()\n"
        'Try(lambda: p.parse_args(["1", "2"])).except_(Exception, '
        "lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "argument n: invalid int value: 'x'\nunrecognized arguments: 2\n"
    )


def test_a_type_raises_argument_type_error(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class Even:\n"
        "    def check(self, s):\n"
        "        n = int(s)\n"
        "        (n % 2 == 1).if_true(lambda: Argparse.ArgumentTypeError.raise_(s + ' is odd'))\n"
        "        return n\n"
        "p = Argparse.ArgumentParser(exit_on_error=False)\n"
        'p.add_argument("n", type=Even().check)\n'
        'Try(lambda: p.parse_args(["3"])).except_(Argparse.ArgumentError, '
        "lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == "argument n: 3 is odd\n"


def test_a_usage_error_ends_the_program(capsys: pytest.CaptureFixture[str]) -> None:
    source = _GREET + 'p.parse_args([])\n"not reached".print()\n'
    with pytest.raises(SystemExit) as exc_info:
        Interpreter().run_source(source)
    assert exc_info.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.endswith(
        "greet: error: the following arguments are required: name\n"
    )


def test_help_ends_the_program_with_status_0(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _GREET + 'p.parse_args(["--help"])\n"not reached".print()\n'
    with pytest.raises(SystemExit) as exc_info:
        Interpreter().run_source(source)
    assert exc_info.value.code == 0
    assert "who to greet" in capsys.readouterr().out


def test_error_reports_a_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        Interpreter().run_source(_GREET + 'p.error("times must be positive")\n')
    assert exc_info.value.code == 2
    assert capsys.readouterr().err.endswith("greet: error: times must be positive\n")


def test_print_help_writes_to_a_file(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "help.txt"
    source = _GREET + (f'f = Path("{target}").open("w")\np.print_usage(f)\nf.close()\n')
    _printed(source, capsys)
    assert target.read_text() == "usage: greet [-h] [-n TIMES] [--shout] name\n"


def test_a_wrong_kind_is_refused_in_poops_words(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _caught("Argparse.ArgumentParser(prog=5)", capsys) == (
        "#ArgumentParser's prog must be a str, got an int\n"
    )
    assert _caught('Argparse.ArgumentParser().add_argument("x", type=5)', capsys) == (
        "#add_argument's type must be a block or a class, got an int\n"
    )
    assert _caught('Argparse.ArgumentParser().add_argument("x", colour=1)', capsys) == (
        "#add_argument has no setting named colour\n"
    )
    assert _caught("Argparse.ArgumentParser().parse_args(5)", capsys) == (
        "#parse_args's args must be a list of strs, got an int\n"
    )
    assert _caught("Argparse.ArgumentParser(formatter_class=5)", capsys) == (
        "#ArgumentParser's formatter_class must be one of Argparse's help "
        "formatters, got an int\n"
    )


def test_a_wrong_value_is_refused_in_argparses_words(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "p = Argparse.ArgumentParser()\n"
        'p.add_argument("--x")\n'
        'Try(lambda: p.add_argument("--x")).except_(Argparse.ArgumentError, '
        "lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "argument --x: conflicting option string: --x\n"
    )


def test_a_formatter_class_is_passed_never_built(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "p = Argparse.ArgumentParser(formatter_class=Argparse.ArgumentDefaultsHelpFormatter)\n"
        'p.add_argument("--n", default=3, help="count")\n'
        'p.format_help().includes("(default: 3)").print()\n'
    )
    assert _printed(source, capsys) == "True\n"
    assert "never built" in _refusal("Argparse.HelpFormatter()")


def test_import_argparse_names_argparse() -> None:
    with pytest.raises(
        ValidationError, match="argparse is already in scope as Argparse"
    ):
        Interpreter().run_source("import argparse")


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            'p = Argparse.ArgumentParser()\np.add_argument("--x")\np.add_argument("--x")\n',
            "ArgumentError: argument --x: conflicting option string: --x",
        ),
        (
            "p = Argparse.ArgumentParser(exit_on_error=False)\n"
            'p.add_argument("n", type=int)\np.parse_args(["x"])\n',
            "ArgumentError: argument n: invalid int value: 'x'",
        ),
        (
            'p = Argparse.ArgumentParser()\np.add_argument("--n", nargs=0)\n',
            "ValueError: nargs for store actions must be != 0",
        ),
    ],
)
def test_a_refusal_left_uncaught_is_raised_as_its_mirror(
    source: str, sentence: str
) -> None:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    assert isinstance(type(exc_info.value.__cause__), PoopExcMeta)
    assert sentence in str(exc_info.value)
