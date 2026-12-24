import pytest

from poop.interpreter import Interpreter

_CLASSES = """
class Asked(dict):
    def __missing__(self, key):
        return key + "?"

class Frozen(frozendict):
    def __missing__(self, key):
        return "frozen"

class Ordered(OrderedDict):
    def __missing__(self, key):
        return "ordered"

class Counting(Counter):
    def __missing__(self, key):
        return 7

class Factory(defaultdict):
    def __missing__(self, key):
        return "past the factory"

class Chained(ChainMap):
    def __missing__(self, key):
        return "chained"

class Getter(Object):
    def __getitem__(self, key):
        return key.upper()

class Loud(dict):
    def __getitem__(self, key):
        return super().at(key) + "!"

class Failing(dict):
    def __missing__(self, key):
        KeyError("mine").raise_()
"""


@pytest.mark.parametrize(
    ("expression", "answer"),
    [
        ('Asked().at("x")', "x?"),
        ('Asked().at_put("x", "held").at("x")', "held"),
        ('Asked().get("x")', "None"),
        ('Asked().includes("x")', "False"),
        ('Frozen().at("x")', "frozen"),
        ('Ordered().at("x")', "ordered"),
        ('Counting().at("x")', "7"),
        ("Factory(lambda: 1).at('x')", "past the factory"),
        ('Chained().at("x")', "chained"),
        # Each mapping of a chain is asked by its own reading.
        ('ChainMap({}, Asked()).at("x")', "x?"),
        ('ChainMap({"x": 1}, Asked()).at("x")', "1"),
        ("ChainMap(defaultdict(lambda: 5)).at('x')", "5"),
        ('Asked().items().mapping.at("x")', "x?"),
        ('Operator.itemgetter("x")(Asked())', "x?"),
        ('Loud().at_put("x", "a").at("x")', "a!"),
        # The templates ask for each name as they meet it.
        ('"{a}".format_map(Asked())', "a?"),
        ('"{a} {a}".format_map(defaultdict(lambda: 3))', "3 3"),
        ('"{a}".format_map(Counter())', "0"),
        ('"{a}".format_map(Getter())', "A"),
        ('"{a}".format_map(Loud().at_put("a", "z"))', "z!"),
        ('"%(a)s" % Asked()', "a?"),
        ('"%(a)s" % defaultdict(lambda: 3)', "3"),
        ('"%(a)s" % ChainMap({"a": 1})', "1"),
        ('"%(a)s" % Getter()', "A"),
        ('b"%(a)s" % {b"a": b"z"}', "b'z'"),
        # Python hands a bare `%s` before a name the mapping itself.
        ("\"%s %(a)s\" % {'a': 1}", "{'a': 1} 1"),
        ("\"%r %(a)s\" % {'a': 1}", "{'a': 1} 1"),
        ("\"%s\" % {'a': 1}", "{'a': 1}"),
        ('String.Template("$a").substitute(Asked())', "a?"),
        ('String.Template("$a $b").substitute(Asked(), a=1)', "1 b?"),
        ('String.Template("$a").safe_substitute({})', "$a"),
        ('String.Formatter().vformat("{a}", (), Asked())', "a?"),
        ('"ab".translate(defaultdict(lambda: "z"))', "zz"),
        ('"ab".translate(defaultdict(None, {97: "z"}))', "zb"),
    ],
)
def test_a_missing_key_is_asked_of_the_mapping(
    expression: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(f"{_CLASSES}\n({expression}).print()")
    assert capsys.readouterr().out == f"{answer}\n"


def test_an_environment_fills_a_template(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("WHO", "me")
    Interpreter().run_source(
        '("%(WHO)s" % Os.environ).print()\n"{WHO}".format_map(Os.environ).print()'
    )
    assert capsys.readouterr().out == "me\nme\n"


@pytest.mark.parametrize(
    ("expression", "sentence"),
    [
        ('{}.at("x")', "dict has no key 'x'"),
        ('defaultdict().at("x")', "defaultdict has no key 'x'"),
        ('ChainMap({}).at("x")', "ChainMap has no key 'x'"),
        ('{}.items().mapping.at("x")', "mappingproxy has no key 'x'"),
        ('Failing().at("x")', "mine"),
        ('"{x}".format_map(Failing())', "mine"),
        ('"{x}".format_map({"a": 1})', "which no argument named: a"),
        ('"{x}".format_map(Os.environ)', "the template asks for 'x', which no"),
        ('"%(x)s" % {"a": 1}', "the template asks for 'x', which the mapping"),
        ('"%(x)s" % ChainMap({})', "the template asks for 'x', which the mapping"),
        (
            'String.Template("$x").substitute({"b": 1}, a=1)',
            "the template asks for 'x', which no argument named: a, b",
        ),
    ],
)
def test_a_key_nothing_answers_is_a_key_error(
    expression: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(
        f"{_CLASSES}\nTry(lambda: {expression})"
        ".except_(KeyError, lambda e: e.message().print()).run()"
    )
    assert sentence in capsys.readouterr().out


@pytest.mark.parametrize("value", ["5", "[1]", "(1,)", '"s"'])
def test_format_map_takes_only_what_is_looked_up_by_key(value: str) -> None:
    with pytest.raises(Exception, match="#format_map expects a mapping, got"):
        Interpreter().run_source(f'"{{a}}".format_map({value})')
