import re
import string

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


_T = 't = String.Template("$who likes ${what}")\n'


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('t.substitute(who="tim", what="tea")', "tim likes tea"),
        ('t.substitute({"who": "ann", "what": 1})', "ann likes 1"),
        # The keywords win over the mapping, as in Python.
        ('t.substitute({"who": "ann", "what": 1}, who="bo")', "bo likes 1"),
        ('t.safe_substitute(who="x")', "x likes ${what}"),
        ("t.safe_substitute()", "$who likes ${what}"),
        ("t.safe_substitute(None)", "$who likes ${what}"),
        ("t.get_identifiers().repr()", "['who', 'what']"),
        ("t.is_valid()", "True"),
        ("t.template", "$who likes ${what}"),
        ('String.Template("$$5").substitute()', "$5"),
        ('String.Template("$ x").is_valid()', "False"),
    ],
)
def test_template_messages(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{_T}{send}.print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("name", "native"),
    [
        ("delimiter", "$"),
        ("idpattern", string.Template.idpattern),
        ("braceidpattern", None),
        ("flags", int(re.IGNORECASE)),
    ],
)
def test_the_class_attributes_are_pythons(
    name: str, native: object, capsys: pytest.CaptureFixture[str]
) -> None:
    printed = _printed(f"String.Template.{name}.repr().print()", capsys)
    assert printed == f"{native!r}\n"


def test_a_subclass_changes_the_delimiter(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class Percent(String.Template):\n"
        '    delimiter = "%"\n'
        'Percent("%x costs $5").substitute(x=1).print()\n'
        'Percent.pattern.pattern.count("%").print()\n'
    )
    assert _printed(source, capsys) == "1 costs $5\n2\n"


def test_a_subclass_changes_flags_and_the_braced_pattern(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Upper(String.Template):\n"
        "    flags = 0\n"
        '    braceidpattern = "[A-Z]+"\n'
        'Upper("$who ${WHO}").safe_substitute(who=1, WHO=2).print()\n'
        'Upper("${who}").is_valid().print()\n'
    )
    assert _printed(source, capsys) == "1 2\nFalse\n"


def test_a_subclass_writes_its_own_pattern(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class At(String.Template):\n"
        '    delimiter = "@"\n'
        '    pattern = "@(?:(?P<escaped>@)|(?P<named>[a-z]+)|'
        '{(?P<braced>[a-z]+)}|(?P<invalid>))"\n'
        'At("@a @@ @{a}").substitute(a=1).print()\n'
        "class Inherits(At):\n"
        "    pass\n"
        'Inherits("$a @a").substitute(a=2).print()\n'
    )
    # Python rebuilds a subclass's pattern from its delimiter unless its own
    # body writes one, so `Inherits` builds one from the `@` it inherits.
    assert _printed(source, capsys) == "1 @ 1\n$a 2\n"


def test_pattern_is_a_compiled_re_pattern(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "String.Template.pattern.class_name().print()\n"
        "String.Template.pattern.pattern.print()\n"
        "(String.Template.pattern.flags & Re.IGNORECASE).print()\n"
    )
    native = string.Template.pattern
    assert _printed(source, capsys) == (
        f"Pattern\n{native.pattern}\n{int(re.IGNORECASE)}\n"
    )


def test_a_subclass_writes_a_compiled_pattern(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class At(String.Template):\n"
        '    delimiter = "@"\n'
        '    pattern = Re.compile("@(?:(?P<escaped>@)|(?P<named>[a-z]+)|'
        '{(?P<braced>[a-z]+)}|(?P<invalid>))")\n'
        'At("@a @@").substitute(a=1).print()\n'
    )
    assert _printed(source, capsys) == "1 @\n"


@pytest.mark.parametrize(
    ("body", "refusal"),
    [
        ("delimiter = 1", "TypeError: Bad.delimiter expects a str, got an int"),
        ('flags = "x"', "TypeError: Bad.flags expects an int, got a str"),
        ("flags = True", "TypeError: Bad.flags expects an int, got a bool"),
        ("idpattern = None", "TypeError: Bad.idpattern expects a str, got a NoneType"),
        (
            "pattern = 3",
            "TypeError: Bad.pattern expects a str or a Pattern, got an int",
        ),
        (
            'pattern = "("',
            "ValueError: Bad.pattern is not a valid pattern: missing ), "
            "unterminated subpattern at position 0",
        ),
    ],
)
def test_a_subclass_attribute_of_the_wrong_kind_is_refused(
    body: str, refusal: str
) -> None:
    assert refusal in _refusal(f"class Bad(String.Template):\n    {body}\n")


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ("String.Template(1)", "TypeError: #Template expects a str, got an int"),
        ("t.substitute(1)", "TypeError: #substitute expects a mapping, got an int"),
        (
            't.substitute(who="tim")',
            "KeyError: the template asks for 'what', which no argument named: who",
        ),
        (
            "t.substitute()",
            "KeyError: the template asks for 'who', which no argument named it",
        ),
        (
            'String.Template("$ x").substitute()',
            "ValueError: Invalid placeholder in string: line 1, col 1",
        ),
    ],
)
def test_template_refusals(send: str, refusal: str) -> None:
    assert refusal in _refusal(f"{_T}{send}")


def test_a_template_s_text_may_be_assigned(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source(
        't = String.Template("$a")\nt.template = "$b"\nt.substitute(b=1).print()'
    )
    assert capsys.readouterr().out == "1\n"


def test_a_refused_pattern_is_a_pattern_in_the_errors_args(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Bad(String.Template):\n"
        '    pattern = r"(?P<badname>.*)|(?P<escaped>@{2})|@(?P<named>[a-z]+)|'
        '@{(?P<braced>[a-z]+)}|(?P<invalid>@)"\n'
        'Try(lambda: Bad("@x").is_valid()).except_(\n'
        '    ValueError, lambda e: e.args.at(1).match("ab").group(0).print()\n'
        ").run()\n"
    )
    assert _printed(source, capsys) == "ab\n"
