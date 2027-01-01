import pytest

from poop import Interpreter
from poop.errors import ExecutionError


def test_a_collection_in_a_template_prints_itself(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "xs = [Date(2026, 1, 2)]\nxs.append(xs)\n"
        "f'{xs} {Counter(\"a\")}'.print()\n"
        "('%s' % xs).print()\n"
    )
    assert capsys.readouterr().out.splitlines() == [
        "[Date(2026, 1, 2), [...]] Counter({'a': 1})",
        "[Date(2026, 1, 2), [...]]",
    ]


@pytest.mark.parametrize(
    "value",
    [
        "TimeDelta(1)",
        "Date(2026, 1, 2)",
        "DateTime(2026, 1, 2, tzinfo=TimeZone.utc)",
        'ZoneInfo("UTC")',
        "HTTPStatus.OK",
        "Re.I | Re.M",
    ],
)
def test_a_template_shows_the_repr_a_value_answers(
    value: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(
        f"x = {value}\n"
        '(x.repr(), f"{x!r}", "{!r}".format(x), "%r" % x, "%a" % (x,)).do('
        "lambda text: text.print())\n"
        'f"{x=}".removeprefix("x=").print()\n'
    )
    shown = capsys.readouterr().out.splitlines()
    assert len(shown) == 6
    assert set(shown) == {shown[0]}


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ("'b' % deque('a')", "not all arguments converted"),
        ("'%d' % [1]", "%d requires a real number, not list"),
        ("bytes([None])", "bytes expects ints, got a NoneType"),
        ("bytearray([[1]])", "bytearray expects ints, got a list"),
    ],
)
def test_a_value_that_does_not_fit_is_refused(source: str, sentence: str) -> None:
    with pytest.raises(ExecutionError) as caught:
        Interpreter().run_source(source)
    assert sentence in str(caught.value)


_CONVERTS = """
class A:
    def __int__(self): return 3
    def __float__(self): return 1.5
    def __bytes__(self): return b"q"
class I:
    def __index__(self): return 10
class N(int):
    def __int__(self): return 9
    def __float__(self): return 9.5
class G(float):
    def __int__(self): return 9
    def __float__(self): return 9.5
class X(float):
    def __index__(self): return 10
class H(Decimal):
    def __float__(self): return 9.5
class S(str):
    def __int__(self): return 7
class Y(bytes):
    def __bytes__(self): return b"z"
class C:
    pass
"""


@pytest.mark.parametrize(
    ("expression", "printed"),
    [
        ('"%d %i %u" % (A(), A(), A())', "3 3 3"),
        ('"%f %g" % (A(), A())', "1.500000 1.5"),
        ('"%d %f %x" % (I(), I(), I())', "10 10.000000 a"),
        ('b"%b %d" % (A(), A())', "b'q 3'"),
        ('"%(a)d" % {"a": A()}', "3"),
        # An `int` is printed as it is, and a `float` too.
        ('"%d %f" % (N(1), N(1))', "1 9.500000"),
        ('"%d %f" % (G(1), G(1))', "9 1.000000"),
        ('"%x" % X(1)', "a"),
        ('"%d %f" % (H("1.5"), H("1.5"))', "1 9.500000"),
        ('"%d %s" % (S("1"), S("1"))', "7 1"),
        ('b"%b" % Y(b"a")', "b'a'"),
    ],
)
def test_percent_asks_a_class_for_its_number(
    expression: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(f"{_CONVERTS}\n({expression}).print()\n")
    assert capsys.readouterr().out == f"{printed}\n"


@pytest.mark.parametrize(
    ("expression", "sentence"),
    [
        ('"%x" % A()', "%x requires an integer, not A"),
        ('"%d" % C()', "%d requires a real number, not C"),
        ('"%f" % S("1")', "%f requires a real number, not S"),
        ('b"%b" % I()', "%b requires a bytes-like object"),
    ],
)
def test_percent_refuses_a_class_with_no_such_number(
    expression: str, sentence: str
) -> None:
    with pytest.raises(ExecutionError) as caught:
        Interpreter().run_source(f"{_CONVERTS}\n{expression}\n")
    assert sentence in str(caught.value)


@pytest.mark.parametrize(
    ("value", "printed"),
    [("Uuid.UUID(int=7)", "7"), ('Ipaddress.ip_address("0.0.1.0")', "256")],
)
def test_percent_d_counts_what_has_an_int(
    value: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(f'("%d" % {value}).print()\n("%d" % ({value},)).print()')
    assert capsys.readouterr().out == f"{printed}\n{printed}\n"
