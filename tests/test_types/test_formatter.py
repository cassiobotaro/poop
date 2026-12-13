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


_F = "f = String.Formatter()\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('f.format("{} and {}", 1, "b")', "1 and b"),
        ('f.format("{0}{0}", "ab")', "abab"),
        ('f.format("{x:>4}|{y!r}", x=7, y="a")', "   7|'a'"),
        ('f.format("{:{w}.2f}", 3.14159, w=6)', "  3.14"),
        ('f.vformat("{0} {n}", ["a"], {"n": 2})', "a 2"),
        (
            'f.parse("a{0!r:>3}b").repr()',
            "[('a', '0', '>3', 'r'), ('b', None, None, None)]",
        ),
        ('f.get_field("0", ["a"], {}).repr()', "('a', 0)"),
        ('f.get_field("n", [], {"n": 1}).repr()', "(1, 'n')"),
        ('f.get_value(0, ["a"], {})', "a"),
        ('f.get_value("n", [], {"n": 1})', "1"),
        ("f.check_unused_args({0}, [1, 2], {}).repr()", "None"),
        ('f.format_field(3.5, ".2f")', "3.50"),
        ('f.convert_field("a", "r")', "'a'"),
        ('f.convert_field("é", "a")', "'\\xe9'"),
        ('f.convert_field(1, "s").class_name()', "str"),
        ("f.convert_field(1, None).class_name()", "int"),
    ],
)
def test_formatter_messages(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{_F}{send}.print()", capsys) == f"{printed}\n"


def test_a_subclass_overrides_get_value(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class Lenient(String.Formatter):\n"
        "    def get_value(self, key, args, kwargs):\n"
        '        return kwargs.get(key, "?")\n'
        'Lenient().format("{a} {b}", a=1).print()\n'
    )
    assert _printed(source, capsys) == "1 ?\n"


def test_a_subclass_overrides_format_field_and_convert_field(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Loud(String.Formatter):\n"
        "    def format_field(self, value, spec):\n"
        "        return super().format_field(value, spec).upper()\n"
        "    def convert_field(self, value, conversion):\n"
        '        loud = conversion == "u"\n'
        "        plain = super().convert_field(\n"
        "            value, loud.if_true_if_false(lambda: None, lambda: conversion)\n"
        "        )\n"
        '        return loud.if_true_if_false(lambda: "<" + plain + ">", lambda: plain)\n'
        'Loud().format("{0} {0!u}", "hi").print()\n'
    )
    assert _printed(source, capsys) == "HI <HI>\n"


def test_a_subclass_checks_unused_args(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class Strict(String.Formatter):\n"
        "    def check_unused_args(self, used, args, kwargs):\n"
        "        (used.len() < args.len()).if_true(\n"
        '            lambda: ValueError.raise_("unused")\n'
        "        )\n"
        'Try(lambda: Strict().format("{0}", 1, 2)).except_(\n'
        "    ValueError, lambda e: e.message().print()\n"
        ").run()\n"
    )
    assert _printed(source, capsys) == "unused\n"


def test_a_subclass_overrides_parse(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class Fixed(String.Formatter):\n"
        "    def parse(self, format_string):\n"
        '        return (format_string == "").if_true_if_false(\n'
        '            lambda: [], lambda: [("<", "0", "", None)]\n'
        "        )\n"
        'Fixed().format("ignored", "x").print()\n'
    )
    assert _printed(source, capsys) == "<x\n"


def test_a_subclass_overrides_get_field(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class Dotted(String.Formatter):\n"
        "    def get_field(self, field_name, args, kwargs):\n"
        "        return (field_name.upper(), field_name)\n"
        'Dotted().format("{a.b}").print()\n'
    )
    assert _printed(source, capsys) == "A.B\n"


def test_get_field_reads_attributes_and_items_as_python_does(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'String.Formatter().format("{0.real}/{1[1]}/{2[k]}", 5, [1, 2], {"k": 3})'
        ".print()\n"
    )
    assert _printed(source, capsys) == "5/2/3\n"


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        (
            'f.format("{0.__class__}", 1)',
            "ValueError: {0.__class__} is forbidden — __class__ starts with _, "
            "and a format field reaches no name a program cannot send",
        ),
        ('f.format("{0:{1._x}}", 1, 2)', "ValueError: {1._x} is forbidden"),
        (
            'f.format("{1}", 1)',
            "IndexError: the template asks for more than the 1 value it was given",
        ),
        (
            'f.format("{0} {1}")',
            "IndexError: the template asks for more than the 0 values it was given",
        ),
        (
            'f.format("{x}", y=1)',
            "KeyError: the template asks for 'x', which no argument named: y",
        ),
        ('f.format("{:d}", 1.5)', "ValueError: a float cannot be formatted with 'd'"),
        ('f.format("{", 1)', "ValueError: Single '{' encountered in template"),
        ('f.parse("}")', "ValueError: Single '}' encountered in template"),
        ('f.format("{0!x}", 1)', "ValueError: #convert_field expects the conversion"),
        (
            'f.convert_field(1, "zz")',
            "ValueError: #convert_field expects the conversion 's', 'r' or 'a', "
            "got 'zz'",
        ),
        ("f.format(1)", "TypeError: #vformat expects a str, got an int"),
        (
            'f.vformat("", 1, {})',
            "TypeError: #vformat expects a collection, got an int",
        ),
        ('f.vformat("", [], 1)', "TypeError: #vformat expects a mapping, got an int"),
        ("f.format_field(1, 2)", "TypeError: #format_field expects a str, got an int"),
    ],
)
def test_formatter_refusals(send: str, refusal: str) -> None:
    assert refusal in _refusal(f"{_F}{send}")


def test_an_override_answering_the_wrong_kind_is_refused() -> None:
    source = (
        "class Bad(String.Formatter):\n"
        "    def format_field(self, value, spec):\n"
        "        return 1\n"
        'Bad().format("{}", 1)\n'
    )
    assert "TypeError: #format_field expects a str, got an int" in _refusal(source)
