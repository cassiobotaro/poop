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
# reason ADR 143 gives.
_LEFT_OUT = {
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


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        pytest.param(
            'p.add_argument_group("g").class_()()',
            "ArgumentGroup has no constructor — a parser answers one, as in "
            'p.add_argument_group("output")',
            id="argument-group",
        ),
        pytest.param(
            "p.add_mutually_exclusive_group().class_()()",
            "MutuallyExclusiveGroup has no constructor — a parser answers one, "
            "as in p.add_mutually_exclusive_group()",
            id="mutually-exclusive-group",
        ),
        pytest.param(
            "p.add_subparsers().class_()()",
            "SubParsersAction has no constructor — a parser answers one, "
            "as in p.add_subparsers()",
            id="subparsers-action",
        ),
    ],
)
def test_what_a_parser_answers_has_no_constructor(send: str, sentence: str) -> None:
    assert f"TypeError: {sentence}" in _refusal(
        f"p = Argparse.ArgumentParser()\n{send}\n"
    )


def test_what_a_parser_answers_reprs_itself(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'p = Argparse.ArgumentParser(prog="tool")\n'
        'p.add_argument("--x").repr().print()\n'
        'p.add_argument_group("g").repr().print()\n'
        "p.add_mutually_exclusive_group(required=True).repr().print()\n"
        "p.repr().print()\n"
        'p.add_subparsers(dest="cmd").repr().print()\n'
        'Argparse.Namespace(a=1, b="x").repr().print()\n'
    )
    assert _printed(source, capsys).splitlines() == [
        "Action(option_strings=['--x'], dest='x')",
        "ArgumentGroup('g')",
        "MutuallyExclusiveGroup(required=True)",
        "ArgumentParser(prog='tool')",
        "SubParsersAction(dest='cmd')",
        "Namespace(a=1, b='x')",
    ]


def test_a_namespace_compares_unequal_and_is_unhashable(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "n = Argparse.Namespace(a=1)\n"
        "(n != Argparse.Namespace(a=2)).print()\n"
        "(n != Argparse.Namespace(a=1)).print()\n"
        "(n != 1).print()\n"
        "Try(lambda: {n: 1}).except_(TypeError, lambda e: e.print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "True\nFalse\nTrue\nTypeError: unhashable type: 'Namespace'\n"
    )


def test_a_namespace_subclass_cannot_hold_a_private_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Opts(Argparse.Namespace):\n"
        "    def hide(self):\n"
        "        self._secret = 1\n"
        "Try(lambda: Opts(a=1).hide())"
        ".except_(AttributeError, lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "Namespace cannot hold _secret — an argument's name starts with a letter\n"
    )


def test_parse_args_fills_the_namespace_it_is_given(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "p = Argparse.ArgumentParser()\n"
        'p.add_argument("--x")\n'
        "n = Argparse.Namespace(y=1)\n"
        '(p.parse_args(["--x", "2"], n) == n).print()\n'
        "n.print()\n"
    )
    assert _printed(source, capsys) == "True\nNamespace(y=1, x='2')\n"


def test_intermixed_parsing_gathers_positionals_around_options(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "p = Argparse.ArgumentParser()\n"
        'p.add_argument("--x")\n'
        'p.add_argument("rest", nargs="*")\n'
        'p.parse_intermixed_args(["a", "--x", "1", "b"]).print()\n'
        'p.parse_known_intermixed_args(["a", "--y", "b"]).print()\n'
        "n = Argparse.Namespace()\n"
        '(p.parse_intermixed_args(["c"], n) == n).print()\n'
        "n.rest.print()\n"
    )
    assert _printed(source, capsys).splitlines() == [
        "Namespace(x='1', rest=['a', 'b'])",
        "Namespace(x=None, rest=['a', 'b']) ['--y']",
        "True",
        "c",
    ]


def test_a_parser_inherits_its_parents_arguments(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "base = Argparse.ArgumentParser(add_help=False)\n"
        'base.add_argument("--v", action="store_true")\n'
        'Argparse.ArgumentParser(parents=[base]).parse_args(["--v"]).v.print()\n'
        "Argparse.ArgumentParser(parents=(base,)).parse_args([]).v.print()\n"
    )
    assert _printed(source, capsys) == "True\nFalse\n"


@pytest.mark.parametrize(
    ("parents", "kind"),
    [
        pytest.param("[1]", "a list", id="list-of-ints"),
        pytest.param('"ab"', "a str", id="str"),
        pytest.param("5", "an int", id="int"),
    ],
)
def test_parents_must_be_a_list_of_parsers(
    parents: str, kind: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(f"Argparse.ArgumentParser(parents={parents})", capsys) == (
        f"#ArgumentParser's parents must be a list of parsers, got {kind}\n"
    )


def test_a_text_setting_is_assigned(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'p = Argparse.ArgumentParser(prog="tool")\n'
        'p.description = "Does things."\n'
        "p.description.print()\n"
        'p.format_help().includes("Does things.").print()\n'
        "p.usage = None\n"
        "p.usage.print()\n"
    )
    assert _printed(source, capsys) == "Does things.\nTrue\nNone\n"
    assert (
        _caught("Argparse.ArgumentParser().set_attr('epilog', 5)", capsys)
        == "#ArgumentParser's epilog must be a str, got an int\n"
    )


def test_add_parser_takes_a_parsers_settings_and_its_own(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "base = Argparse.ArgumentParser(add_help=False)\n"
        'base.add_argument("--v", action="store_true")\n'
        'p = Argparse.ArgumentParser(prog="tool")\n'
        'sub = p.add_subparsers(dest="cmd")\n'
        'add = sub.add_parser("add", help=None, aliases=["a"], prog="tool-add", '
        'description="Adds.", parents=[base])\n'
        "add.prog.print()\n"
        "add.description.print()\n"
        'args = p.parse_args(["a", "--v"])\n'
        "args.cmd.print()\n"
        "args.v.print()\n"
        "sub.choices.print()\n"
    )
    assert _printed(source, capsys) == "tool-add\nAdds.\na\nTrue\nadd a\n"


def test_add_parser_refuses_an_unknown_setting(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = 'Argparse.ArgumentParser().add_subparsers().add_parser("rm", colour=1)'
    assert _caught(source, capsys) == "#add_parser has no setting named colour\n"


def test_an_argument_error_is_about_an_action() -> None:
    with pytest.raises(ExecutionError, match="must be an Action, got an int"):
        Interpreter().run_source('Argparse.ArgumentError(1, "bad")')


def test_a_parse_known_args_that_answers_no_pair_is_refused() -> None:
    source = """
class Odd(Argparse.ArgumentParser):
    def parse_known_args(self, args=None, namespace=None):
        return 1
Odd().parse_args([])
"""
    with pytest.raises(
        ExecutionError, match=r"must answer a \(Namespace, list\) tuple"
    ):
        Interpreter().run_source(source)


def test_an_exit_override_may_send_super_exit(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Leaving(Argparse.ArgumentParser):
    def exit(self, status=0, message=None):
        ("leaving", status).print()
        super().exit(status, message)
Leaving(prog="p").parse_args(["-h"])
"""
    with pytest.raises(SystemExit):
        Interpreter().run_source(source)
    assert capsys.readouterr().out.endswith("leaving 0\n")


# --- a program's own action ---

_UPPER = (
    "class Upper(Argparse.Action):\n"
    "    def __init__(self, option_strings, dest, suffix='', **kwargs):\n"
    "        self.suffix = suffix\n"
    "        super().__init__(option_strings, dest, **kwargs)\n"
    "    def __call__(self, parser, namespace, values, option_string=None):\n"
    "        (parser.prog, option_string).print()\n"
    "        namespace.set_attr(self.dest, values.upper() + self.suffix)\n"
    'p = Argparse.ArgumentParser(prog="app", exit_on_error=False)\n'
)


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        (
            'p.add_argument("--name", action=Upper)\n'
            'p.parse_args(["--name", "ana"]).print()',
            "app --name\nNamespace(name='ANA')\n",
        ),
        (
            'p.add_argument("name", action=Upper, suffix="!")\n'
            'p.parse_args(["ana"]).print()',
            "app None\nNamespace(name='ANA!')\n",
        ),
        (
            'p.add_argument_group("g").add_argument("-n", action=Upper, default="d")\n'
            "p.parse_args([]).print()",
            "Namespace(n='d')\n",
        ),
        (
            'sub = p.add_subparsers().add_parser("go")\n'
            'sub.add_argument("name", action=Upper)\n'
            'p.parse_args(["go", "ana"]).print()',
            "app go None\nNamespace(name='ANA')\n",
        ),
        (
            'a = p.add_argument("--name", action=Upper, suffix="?", type=str, help="h")\n'
            "(a.class_name(), a.suffix, a.type.name(), a.help, a.dest).print()\n"
            "a.print()",
            "Upper ? str h name\nUpper(option_strings=['--name'], dest='name')\n",
        ),
    ],
)
def test_a_program_s_action_runs(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(_UPPER + send, capsys) == printed


def test_an_action_s_settings_are_assigned(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'p = Argparse.ArgumentParser(prog="app")\n'
        'a = p.add_argument("-n", "--num")\n'
        "a.type = int\n"
        "a.default = 3\n"
        "a.dest = 'count'\n"
        "a.metavar = 'N'\n"
        "p.parse_args([]).print()\n"
        'p.parse_args(["-n", "5"]).print()\n'
        "a.required = True\n"
        "a.required.print()\n"
        "a.type = None\n"
        "a.type.print()\n"
        "p.format_usage().print(end='')\n"
    )
    assert _printed(source, capsys) == (
        "Namespace(count=3)\nNamespace(count=5)\nTrue\nNone\nusage: app [-h] -n N\n"
    )


def test_an_action_s_format_usage_is_the_help_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Switch(Argparse.Action):\n"
        "    def format_usage(self):\n"
        '        return "--x | --y"\n'
        'p = Argparse.ArgumentParser(prog="app", add_help=False)\n'
        'p.add_argument("--x", action=Switch, nargs=0)\n'
        "p.format_usage().print(end='')\n"
        'Argparse.Action(["-x"], "x").format_usage().print()\n'
    )
    assert _printed(source, capsys) == "usage: app [--x | --y]\n-x\n"


@pytest.mark.parametrize(
    ("body", "kind", "sentence"),
    [
        (
            'Argparse.ArgumentError(self, "never").raise_()',
            "Argparse.ArgumentError",
            "argument x: never",
        ),
        ('ValueError.raise_("mine")', "ValueError", "mine"),
    ],
)
def test_what_an_action_raises(
    body: str, kind: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        "class A(Argparse.Action):\n"
        "    def __call__(self, parser, namespace, values, option_string=None):\n"
        f"        {body}\n"
        "p = Argparse.ArgumentParser(exit_on_error=False)\n"
        'p.add_argument("x", action=A)\n'
        f'Try(lambda: p.parse_args(["1"])).except_({kind}, '
        "lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == f"{sentence}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            'Argparse.ArgumentParser().add_argument("x", action=5)',
            "#add_argument's action must be a str, got an int",
        ),
        (
            'Argparse.ArgumentParser().add_argument("x", action="store", sep=1)',
            "#add_argument has no setting named sep",
        ),
        ('Argparse.Action("-x", 5)', "#Action's option_strings must be a list of strs"),
        ('Argparse.Action(["-x"], 5)', "#Action's dest must be a str, got an int"),
    ],
)
def test_an_action_s_refusals(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(send, capsys).startswith(sentence)


def test_an_action_with_no_call_of_its_own(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "p = Argparse.ArgumentParser()\n"
        'p.add_argument("x", action=Argparse.Action)\n'
        'Try(lambda: p.parse_args(["1"])).except_(NotImplementedError, '
        "lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "Action does nothing when its argument is met — a subclass defines the call\n"
    )


def test_subcommands_are_built_by_the_parser_class_given(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Quiet(Argparse.ArgumentParser):
    def error(self, message):
        ValueError.raise_(message)

p = Argparse.ArgumentParser(prog="p")
go = p.add_subparsers(dest="cmd", parser_class=Quiet).add_parser("go")
go.add_argument("n", type=int)
go.class_().name().print()
p.parse_args(["go", "3"]).n.print()
Try(lambda: p.parse_args(["go", "x"])).except_(
    ValueError, lambda e: e.message().print()
).run()
"""
    assert _printed(source, capsys) == (
        "Quiet\n3\nargument n: invalid int value: 'x'\n"
    )


def test_a_parser_class_of_the_wrong_kind_is_refused() -> None:
    assert "parser_class must be a class of ArgumentParser, got an int" in _refusal(
        "Argparse.ArgumentParser().add_subparsers(parser_class=5)"
    )


def test_an_argument_error_holds_the_action_it_is_about(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Main:\n"
        "    def caught(self, p, *args):\n"
        "        return (Try(lambda: p.parse_args([*args]))\n"
        "            .except_(Argparse.ArgumentError, lambda e: e.args.at(0)).run())\n"
        'p = Argparse.ArgumentParser(prog="p", exit_on_error=False)\n'
        'n = p.add_argument("--n", type=int)\n'
        'subs = p.add_subparsers(dest="which")\n'
        'Main().caught(p, "--n", "x").is_identical(n).print()\n'
        'Main().caught(p, "nope").is_identical(subs).print()\n'
    )
    assert _printed(source, capsys) == "True\nTrue\n"
