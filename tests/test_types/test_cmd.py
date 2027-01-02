import cmd
from typing import Any

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.executor import execute
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.cmd_ import CmdModule

_SHELL = '''
class Shell(Cmd.Cmd):
    use_rawinput = False
    prompt = "> "

    def do_greet(self, arg):
        """Greet someone: greet NAME."""
        self.stdout.write("Hello, " + arg + "!\\n")

    def help_bye(self):
        self.stdout.write("Leave the shell.\\n")

    def do_bye(self, arg):
        return True

    def do_secret(self, arg):
        self.stdout.write("psst\\n")

    def complete_greet(self, text, line, begidx, endidx):
        return list(["Ana", "Bia"].filter(lambda name: name.startswith(text)))
'''


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _session(lines: str, source: str = _SHELL, *, after: str = "") -> str:
    """What `Shell` writes to its `stdout` when it reads `lines`."""
    program = source + (
        "out = Io.StringIO()\n"
        f"shell = Shell(stdin=Io.StringIO({lines!r}), stdout=out)\n"
        "shell.cmdloop()\n"
        f"{after}"
        "result = out.getvalue()\n"
    )
    interpreter = Interpreter()
    namespace = interpreter.new_namespace()
    execute(interpreter.transform_source(program), namespace=namespace)
    return str(namespace["result"])


def _native(source: str = _SHELL) -> Any:
    interpreter = Interpreter()
    namespace = interpreter.new_namespace()
    execute(
        interpreter.transform_source(source + "shell = Shell()\n"), namespace=namespace
    )
    return namespace["shell"]._native


def test_cmd_mirrors_cmd_s_all() -> None:
    mirrored = {name for name in vars(CmdModule) if is_message(name)}
    assert mirrored == set(cmd.__all__)


def test_cmd_is_named_cmd(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Cmd.name().print()\nCmd.Cmd.name().print()", capsys) == (
        "Cmd\nCmd\n"
    )


def test_cmd_has_no_instances() -> None:
    assert (
        "TypeError: Cmd has no instances — subclass its Cmd, as in class Shell(Cmd.Cmd)"
    ) in _refusal("Cmd()")


def test_cmd_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Cmd = 1")


def test_a_shell_sends_each_line_to_its_do_method() -> None:
    assert _session("greet Ana\ngreet  Bia \nbye\ngreet nobody\n") == (
        "> Hello, Ana!\n> Hello, Bia!\n> "
    )


def test_a_shell_ends_at_the_end_of_its_input_with_eof() -> None:
    source = _SHELL + (
        "    def do_EOF(self, arg):\n"
        '        self.stdout.write("bye\\n")\n'
        "        return True\n"
    )
    assert _session("greet Ana\n", source) == "> Hello, Ana!\n> bye\n"


def test_an_unknown_command_is_python_s_unknown_syntax() -> None:
    assert _session("dance now\nbye\n") == "> *** Unknown syntax: dance now\n> "


def test_an_empty_line_repeats_the_last_command() -> None:
    assert _session("greet Ana\n\nbye\n", after="shell.lastcmd.print()\n") == (
        "> Hello, Ana!\n> Hello, Ana!\n> "
    )


def test_help_lists_the_commands_by_their_docs() -> None:
    assert _session("help\nbye\n") == (
        "> \n"
        "Documented commands (type help <topic>):\n"
        "========================================\n"
        "bye  greet  help\n"
        "\n"
        "Undocumented commands:\n"
        "======================\n"
        "secret\n"
        "\n"
        "> "
    )


def test_help_on_a_command_prints_its_docstring_or_help_method() -> None:
    assert _session("help greet\nhelp bye\nhelp secret\nhelp help\nbye\n") == (
        "> Greet someone: greet NAME.\n"
        "> Leave the shell.\n"
        "> *** No help on secret\n"
        '> List available commands with "help" or detailed help with "help cmd".\n'
        "> "
    )


def test_a_program_overrides_the_hooks(capsys: pytest.CaptureFixture[str]) -> None:
    source = _SHELL + (
        "    def preloop(self):\n"
        '        "start".print()\n'
        "    def postloop(self):\n"
        '        "end".print()\n'
        "    def precmd(self, line):\n"
        "        return line.lower()\n"
        "    def postcmd(self, stop, line):\n"
        '        ("ran " + line).print()\n'
        "        return stop\n"
        "    def default(self, line):\n"
        '        ("what is " + line + "?").print()\n'
        "    def emptyline(self):\n"
        '        "nothing".print()\n'
    )
    assert _session("GREET Ana\nDance\n\nBYE\n", source) == ("> Hello, ana!\n> > > ")
    assert capsys.readouterr().out == (
        "start\nran greet ana\nwhat is dance?\nran dance\nnothing\nran \nran bye\nend\n"
    )


def test_a_hook_reaches_python_s_through_super() -> None:
    source = _SHELL + (
        "    def default(self, line):\n"
        '        self.stdout.write("! ")\n'
        "        super().default(line)\n"
        "    def emptyline(self):\n"
        "        return super().emptyline()\n"
        "    def onecmd(self, line):\n"
        "        return super().onecmd(line.strip())\n"
        "    def do_help(self, arg):\n"
        '        self.stdout.write("? ")\n'
        "        super().do_help(arg)\n"
    )
    assert _session("  greet Ana  \nhop\n\nhelp greet\nbye\n", source) == (
        "> Hello, Ana!\n> ! *** Unknown syntax: hop\n> ! *** Unknown syntax: hop\n"
        "> ? Greet someone: greet NAME.\n> "
    )


def test_the_queue_and_the_intro_are_read_first() -> None:
    program = _SHELL + (
        "out = Io.StringIO()\n"
        'shell = Shell(stdin=Io.StringIO("bye\\n"), stdout=out)\n'
        'shell.cmdqueue.append("greet Ana")\n'
        'shell.cmdloop("Welcome.")\n'
        "shell.intro.print()\n"
        "shell.cmdqueue.print()\n"
        "shell.stdin.readline().print()\n"
        "out.getvalue().print()\n"
    )
    interpreter = Interpreter()
    namespace = interpreter.new_namespace()
    execute(interpreter.transform_source(program), namespace=namespace)
    assert str(namespace["shell"].intro) == "Welcome."
    assert str(namespace["out"].getvalue()) == "Welcome.\nHello, Ana!\n> "


def test_a_class_s_intro_is_written_before_the_first_prompt() -> None:
    source = _SHELL + '    intro = "Hi."\n'
    assert _session("bye\n", source) == "Hi.\n> "


def test_a_program_sends_one_command(capsys: pytest.CaptureFixture[str]) -> None:
    source = _SHELL + (
        "shell = Shell()\n"
        'shell.onecmd("greet Ana")\n'
        'shell.onecmd("bye").print()\n'
        "shell.lastcmd.print()\n"
        'shell.parseline("greet Ana Bia").at(1).print()\n'
        'shell.parseline("?").at(0).print()\n'
        'shell.columnize(["a", "bb", "ccc"], 6)\n'
        "shell.completekey.print()\n"
        "shell.stdout.is_instance(Io.StringIO).print()\n"
        'shell.precmd("x").print()\n'
        'shell.postcmd(True, "x").print()\n'
        "shell.preloop().print()\n"
        "shell.postloop().print()\n"
        'shell.completedefault("a", "a", 0, 1).print()\n'
        "shell.print()\n"
        'shell.lastcmd = "greet Bia"\n'
        "shell.emptyline()\n"
        "shell.prompt.print()\n"
        "Cmd.Cmd().use_rawinput.print()\n"
    )
    assert _printed(source, capsys) == (
        "Hello, Ana!\nTrue\nbye\nAna Bia\nhelp\na\nbb\nccc\ntab\nFalse\nx\nTrue\n"
        "None\nNone\n\n<Shell>\nHello, Bia!\n> \nTrue\n"
    )


def test_python_completes_a_command_and_its_arguments() -> None:
    native = _native()
    assert native.completenames("gr", "gr", 0, 2) == ["greet"]
    assert native.complete_greet("A", "greet A", 6, 7) == ["Ana"]
    assert native.completedefault("x", "x", 0, 1) == []
    assert native.get_names().count("do_greet") == 1


def test_a_missing_command_is_python_s_attribute_error() -> None:
    native = _native()
    with pytest.raises(AttributeError):
        native.do_dance  # noqa: B018 — the lookup is the test
    with pytest.raises(AttributeError):
        native.other  # noqa: B018 — the lookup is the test


def test_a_queued_line_must_be_a_str() -> None:
    assert "TypeError: #cmdloop's queued line must be a str, got an int" in _refusal(
        _SHELL + 'shell = Shell(stdin=Io.StringIO(""))\n'
        "shell.cmdqueue.append(1)\n"
        "shell.cmdloop()\n"
    )


@pytest.mark.parametrize(
    ("source", "message"),
    [
        (
            "Cmd.Cmd(stdin=1)",
            "#Cmd's stdin must be a file opened as text or none, got an int",
        ),
        (
            "Cmd.Cmd(stdout=Io.BytesIO())",
            "#Cmd's stdout must be a file opened as text or none, got a BytesIO",
        ),
        (
            "Cmd.Cmd(completekey=1)",
            "#Cmd's completekey must be a str or none, got an int",
        ),
        ("Cmd.Cmd().cmdloop(1)", "#cmdloop's intro must be a str or none, got an int"),
        ("Cmd.Cmd().onecmd(1)", "#onecmd's line must be a str, got an int"),
        ("Cmd.Cmd().lastcmd = 1", "#lastcmd's value must be a str, got an int"),
        ("Cmd.Cmd().intro = 1", "#intro's value must be a str or none, got an int"),
        (
            "Cmd.Cmd().columnize([1])",
            "#columnize's list must be a list of strs, got a list",
        ),
        (
            'Cmd.Cmd().columnize(["a"], "80")',
            "#columnize's displaywidth must be an int, got a str",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(source: str, message: str) -> None:
    assert f"TypeError: {message}" in _refusal(source)


def test_a_cmd_with_no_completekey_reads_none(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed("Cmd.Cmd(completekey=None).completekey.print()", capsys) == (
        "None\n"
    )


def test_an_error_in_a_command_reaches_the_program() -> None:
    source = _SHELL + "    def do_fail(self, arg):\n        return 1 / 0\n"
    assert "ZeroDivisionError" in _refusal(
        source + 'Shell(stdin=Io.StringIO("fail\\n")).cmdloop()\n'
    )


def test_help_prints_the_docstring_of_the_programs_do_help(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Shell(Cmd.Cmd):\n"
        "    def do_help(self, arg):\n"
        '        """Mine."""\n'
        "        return super().do_help(arg)\n"
        'Shell().onecmd("help help")\n'
        "class Plain(Cmd.Cmd):\n"
        "    def do_x(self, arg):\n"
        "        None\n"
        'Plain().onecmd("help help")\n'
    )
    assert _printed(source, capsys) == f"Mine.\n{cmd.Cmd.do_help.__doc__}\n"
