import sys
import unittest.mock

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.unittest_ import Unittest

M = Unittest.mock

# `FILTER_DIR` is read off the module by Python's mocks, and a class of POOP's
# holds no module's state (ADR 362).
_LEFT_OUT = {"FILTER_DIR"}

# What Python's mocks answer beside their documented messages: the methods it
# keeps for itself carry an underscore.
_MOCKS = [
    "Mock",
    "MagicMock",
    "NonCallableMock",
    "NonCallableMagicMock",
    "AsyncMock",
    "ThreadingMock",
    "PropertyMock",
]

_SHOP = """
class Shop:
    tax = 2

    def price(self, item):
        return 10


class Empty:
    pass


M = Unittest.mock
"""


@pytest.fixture(autouse=True)
def _nothing_left_patched():
    yield
    unittest.mock.patch.stopall()


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(_SHOP + source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(_SHOP + source)
    return str(exc_info.value)


# --- the names ---


def test_it_mirrors_every_name_of_unittest_mock() -> None:
    mirrored = {name for name in vars(M) if is_message(name)}
    documented = {*unittest.mock.__all__, "ThreadingMock", "InvalidSpecError"}
    assert mirrored == documented - _LEFT_OUT


@pytest.mark.parametrize("name", _MOCKS)
def test_a_mock_answers_every_message_of_python_s(name: str) -> None:
    pythons = {n for n in dir(getattr(unittest.mock, name)) if is_message(n)}
    assert pythons <= set(dir(getattr(M, name))) | {
        n for kind in getattr(M, name).__mro__ for n in vars(kind)
    }


def test_patch_answers_every_message_of_python_s() -> None:
    pythons = {n for n in vars(unittest.mock.patch) if is_message(n)}
    assert pythons <= {n for n in vars(type(M.patch)) if is_message(n)}


# --- what it refuses ---


@pytest.mark.parametrize(
    ("sent", "refusal"),
    [
        ("M()", "TypeError: Unittest.mock has no instances — build one of its mocks"),
        (
            "M.Mock(side_effect=3)",
            "TypeError: #side_effect must be a block, an exception or a collection, "
            "got an int",
        ),
        ("M.Mock(name=3)", "TypeError: #name must be a str, got an int"),
        (
            'M.patch("fetch")',
            "TypeError: #patch expects the name of what it replaces, as in "
            'Unittest.mock.patch("__main__.fetch")',
        ),
        (
            'M.patch.object("Shop", "price")',
            "TypeError: 'Shop' must be the actual object to be patched, not a str",
        ),
        (
            'M.patch.object(Shop, "_price")',
            "AttributeError: #patch's attribute must be a message, got '_price'",
        ),
        (
            'M.patch.object(Shop, "price", new_callable=3)',
            "TypeError: #patch's new_callable must be a class or a block, got an int",
        ),
        (
            'M.patch("gone.thing").start()',
            "ValueError: Cannot resolve 'gone': this program has no gone in scope",
        ),
        (
            'M.patch("__main__.gone").start()',
            "AttributeError: the program does not have the attribute 'gone'",
        ),
        (
            "M.patch.multiple(Shop)",
            "ValueError: Must supply at least one keyword argument with patch.multiple",
        ),
        ("M.patch.dict(3)", "TypeError: #dict's in_dict must be a dict, got an int"),
        (
            'M.patch.object(Shop, "price")(3)',
            "TypeError: a patch is sent a method or a class, got an int",
        ),
        (
            "M.Mock().assert_has_calls(3)",
            "TypeError: #assert_has_calls's calls must be a list of calls, got an int",
        ),
        (
            'M.Mock().attach_mock(3, "a")',
            "TypeError: #attach_mock expects a mock, got an int",
        ),
        ("M.seal(3)", "TypeError: #seal expects a mock, got an int"),
        (
            "M.mock_open(read_data=3)",
            "TypeError: #mock_open's read_data must be a str or a bytes, got an int",
        ),
        ("M.Mock(spec=M.Mock())", "InvalidSpecError: Cannot spec a Mock object."),
        ("M.Mock() + 1", "TypeError: Mock does not understand #+ with an int"),
        (
            "M.MagicMock(spec=Empty) + 1",
            "TypeError: MagicMock does not understand #+ with an int",
        ),
        (
            "list(M.MagicMock(spec=Empty))",
            "TypeError: MagicMock was made after a class that writes no __iter__",
        ),
    ],
)
def test_a_refusal(sent: str, refusal: str) -> None:
    assert refusal in _refusal(sent)


@pytest.mark.parametrize(
    ("target", "refusal"),
    [
        ('int, "bit_length"', "AttributeError"),
        ('Os, "name"', "AttributeError: Os computes #name — it cannot be patched"),
        ('Sys, "argv"', "TypeError: Sys.argv must be a list, got an int"),
        ('Sys, "orig_argv"', "AttributeError: Sys is a POOP builtin"),
        ('Os, "gone"', "AttributeError: Os does not have the attribute 'gone'"),
    ],
)
def test_what_cannot_be_patched(target: str, refusal: str) -> None:
    before = Unittest.TestCase
    assert refusal in _refusal(f"M.patch.object({target}, new=3).start()")
    assert Unittest.TestCase is before


# --- what differs from Python's ---


@pytest.mark.parametrize(
    ("shown", "text"),
    [
        ("M.Mock()", "<Mock>"),
        ('M.Mock(name="pay").a.b()', "<Mock name='pay.a.b()'>"),
        ("M.MagicMock(spec=Shop)", "<MagicMock spec='Shop'>"),
        ("M.create_autospec(lambda x: x)", "<function"),
        ("M.ANY", "<ANY>"),
        ("M.sentinel.found", "sentinel.found"),
        ("M.DEFAULT", "sentinel.DEFAULT"),
        ("M.call.save(1, b=2)", "call.save(1, b=2)"),
    ],
)
def test_a_mock_shows_no_address(
    shown: str, text: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({shown}).print()", capsys).startswith(text)


def test_an_object_s_own_message_is_the_spec_s_when_it_wrote_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Page:
    def print(self):
        return "on paper"

m = M.Mock(spec=Page)
m.print()
m.print.call_count.repr().print()
n = M.Mock()
n.print = M.Mock(return_value=3)
n.print().repr().print()
"""
    assert _printed(source, capsys) == "1\n3\n"


def test_a_copy_of_a_sentinel_is_itself(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
a = M.sentinel.a
(Copy.copy(a).is_identical(a), Copy.deepcopy([a]).at(0).is_identical(a)).print()
"""
    assert _printed(source, capsys) == "True True\n"


def test_a_program_s_override_is_what_python_sends(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Loud(M.MagicMock):
    def assert_called_with(self, *args, **kwargs):
        "checking".print()
        super().assert_called_with(*args, **kwargs)

    def configure_mock(self, **kwargs):
        kwargs.print()
        super().configure_mock(**kwargs)


m = Loud(size=3)
m.child(1)
m.child.assert_called_once_with(1)
m.size.print()
"""
    assert _printed(source, capsys) == "{'size': 3}\nchecking\n3\n"


def test_what_a_program_raises_in_a_side_effect_is_its_own(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Broken(TypeError):
    pass


class Each:
    def __iter__(self):
        Broken("mine").raise_()


Try(lambda: M.Mock(side_effect=Each())).except_(
    Broken, lambda e: e.message().print()
).run()
Try(lambda: M.Mock(side_effect=lambda: Broken("again").raise_())()).except_(
    Broken, lambda e: e.message().print()
).run()
"""
    assert _printed(source, capsys) == "mine\nagain\n"


def test_a_mocked_file_answers_what_poop_s_does(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
opened = M.mock_open(read_data="one\\ntwo\\n")
With(lambda: opened()).do(lambda f: f.do(lambda line: line.repr().print()))
M.mock_open(read_data=b"ab")().read(1).repr().print()
"""
    assert _printed(source, capsys) == "'one\\n'\n'two\\n'\nb'a'\n"


# --- what a patch puts back ---


def test_a_module_is_whole_again_after_a_patch(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
before = Os.getcwd()
p = M.patch.object(Os, "getcwd", return_value="/x")
p.start()
Os.getcwd().print()
p.stop()
(Os.getcwd() == before).print()
With(lambda: M.patch.dict(Os.environ, {"POOP_MOCK": "1"})).do(
    lambda _: Os.environ.at("POOP_MOCK").print()
)
Os.environ.get("POOP_MOCK").print()
"""
    assert _printed(source, capsys) == "/x\nTrue\n1\nNone\n"


def test_a_patch_is_undone_when_the_body_fails(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Try(
    lambda: With(lambda: M.patch.object(Shop, "tax", 9)).do(lambda tax: 1 / 0)
).except_(ZeroDivisionError, lambda e: Shop.tax.print()).run()
"""
    assert _printed(source, capsys) == "2\n"


def test_a_class_of_tests_is_patched_test_by_test(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class T(Unittest.TestCase):
    def test_a(self, tax):
        tax.return_value = 1
        self.assertEqual(Shop.tax(), 1)

    def helper(self):
        return 1


T = M.patch.object(Shop, "tax")(T)
result = Unittest.main(exit=False, verbosity=0).result
(result.testsRun, result.wasSuccessful(), Shop.tax).print()
M.patch.TEST_PREFIX.print()
"""
    assert _printed(source, capsys) == "1 True 2\ntest\n"


def test_a_value_of_an_object_is_patched_and_put_back(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Held:
    def __init__(self):
        self.size = 1


h = Held()
With(lambda: M.patch.object(h, "size", 5)).do(lambda _: h.size.print())
h.size.print()
With(lambda: M.patch.object(h, "other", create=True)).do(
    lambda other: h.other.is_identical(other).print()
)
h.has_attr("other").print()
"""
    assert _printed(source, capsys) == "5\n1\nTrue\nFalse\n"


def test_a_class_of_threading_mocks_says_how_long_it_waits(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Quick(M.ThreadingMock):
    DEFAULT_TIMEOUT = 0.01


say = lambda wait: Try(wait).except_(AssertionError, lambda e: e.message().print())
m = Quick(name="q")
say(lambda: m.wait_until_called()).run()
say(lambda: m.save.wait_until_called()).run()
say(lambda: m.wait_until_any_call_with(1)).run()
M.ThreadingMock.DEFAULT_TIMEOUT.print()
"""
    assert _printed(source, capsys) == (
        "q was not called before timeout(0.01).\n"
        "save was not called before timeout(0.01).\n"
        "q(1) call not found\nNone\n"
    )


def test_two_patches_over_a_test_hand_over_both_mocks(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class T(Unittest.TestCase):
    def test_a(self, price, tax):
        self.assertEqual(Shop.tax, tax)
        self.assertIsNot(price, tax)

    test_a = M.patch.object(Shop, "tax")(M.patch.object(Shop, "price")(test_a))


Unittest.main(exit=False, verbosity=0).result.wasSuccessful().print()
"""
    assert _printed(source, capsys) == "True\n"


def test_an_awaited_program_error_is_its_own(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Broken(TypeError):
    pass


class Main:
    async def run(self):
        m = M.AsyncMock(side_effect=Broken("mine"))
        waiting = m()
        Try(lambda: waiting).except_(Broken, lambda e: e.message().print()).await_()


Async.run(Main().run())
"""
    assert _printed(source, capsys) == "mine\n"


def test_the_words_of_a_program_are_patched(
    capsys: pytest.CaptureFixture[str],
) -> None:
    before = sys.argv
    source = """
With(lambda: M.patch.object(Sys, "argv", ["prog", "7"])).do(
    lambda _: (Sys.argv.at(1).print(), parser.parse_args().n.print())
)
out = Io.StringIO()
With(lambda: M.patch("sys.stdout", out)).do(lambda _: "hidden".print())
out.getvalue().repr().print()
"""
    parser = 'parser = Argparse.ArgumentParser()\nparser.add_argument("n")\n'
    assert _printed(parser + source, capsys) == "7\n7\n'hidden\\n'\n"
    assert sys.argv is before


@pytest.mark.parametrize(
    ("sent", "printed"),
    [
        ("int(g)", "1"),
        ("float(g)", "1.0"),
        ("complex(g)", "1j"),
        ("[5, 6].at(g)", "6"),
        ('"%d %.1f" % (g, g)', "1 1.0"),
        ("Math.sqrt(g)", "1.0"),
        ("Cmath.sqrt(g)", "(0.7071067811865476+0.7071067811865475j)"),
        ("Operator.index(g)", "1"),
        ("list(range(g))", "0"),
        ("Math.floor(g)", "<MagicMock name='mock.__floor__()'>"),
        ("Math.ceil(g)", "<MagicMock name='mock.__ceil__()'>"),
        ("Math.trunc(g)", "<MagicMock name='mock.__trunc__()'>"),
    ],
)
def test_a_magic_mock_is_converted(
    sent: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"g = M.MagicMock()\n({sent}).print()", capsys) == f"{printed}\n"


def test_a_conversion_is_set_and_recorded(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
class Gauge(M.MagicMock):
    pass


g = Gauge(**{
    "__int__.return_value": 7,
    "__float__.side_effect": ValueError("no"),
    "__fspath__.return_value": "/srv/a",
})
int(g).print()
Try(lambda: float(g)).except_(ValueError, lambda e: e.message().print()).run()
Os.path.basename(g).print()
g.mock_calls.repr().print()
"""
    assert _printed(source, capsys) == (
        "7\nno\na\n[call.__int__(), call.__float__(), call.__fspath__()]\n"
    )


def test_a_mock_of_a_class_with_no_conversion_is_refused_one() -> None:
    source = """
class Shop:
    def open(self):
        return True


int(M.MagicMock(spec=Shop))
"""
    with pytest.raises(ExecutionError, match="writes no __int__"):
        Interpreter().run_source("M = Unittest.mock\n" + source)


def test_a_magic_mock_is_an_async_stream(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
class Main:
    async def run(self):
        g = M.MagicMock(**{"__aiter__.return_value": [1, "b"]})
        Async.for_each(g, lambda each: each.print()).await_()
        Async.for_each(M.MagicMock(), lambda each: each.print()).await_()


Async.run(Main().run())
"""
    assert _printed(source, capsys) == "1\nb\n"


def test_calls_that_do_not_fit_a_line_are_written_one_to_a_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
m = M.Mock()
range(3).do(lambda i: m.save(i, name="a fairly long value"))
m.mock_calls.repr().print()
m.save.call_args_list.repr().print()
"""
    native = unittest.mock.Mock()
    for i in range(3):
        native.save(i, name="a fairly long value")
    expected = f"{native.mock_calls!r}\n{native.save.call_args_list!r}\n"
    assert _printed(source, capsys) == expected
    assert expected.count("\n") == 6


@pytest.mark.parametrize(
    ("sought", "found"),
    [
        ("[M.call(1), M.call(2)]", True),
        ("[M.call(1), M.call(3)]", False),
        ("M.call(2)", True),
        ("[]", True),
        ("[M.call(3), M.call(4), M.call(5)]", False),
    ],
)
def test_a_run_of_calls_is_found_among_them(
    sought: str, found: bool, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"m = M.Mock()\n[1, 2, 3].do(m)\nm.mock_calls.includes({sought}).print()"
    assert _printed(source, capsys) == f"{found}\n"


_SPECD = """
class Shop:
    def price(self, item):
        return 10
    async def fetch(self, item):
        return 20
"""


@pytest.mark.parametrize(
    ("asked", "answer"),
    [
        ("f.assert_called_with(1)", "None"),
        ("f.assert_called_once_with(item=1)", "None"),
        ("f.assert_called_once()", "None"),
        ("f.assert_any_call(1)", "None"),
        ("f.assert_has_calls([M.call(1)])", "None"),
        ("f.assert_has_calls([M.call(1)], any_order=True)", "None"),
        ("f.reset_mock()", "None"),
        ("f.call_count", "1"),
    ],
)
@pytest.mark.parametrize("spec", ["lambda item: item", "Shop().price"])
def test_an_autospecced_function_checks_its_calls(
    spec: str, asked: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"{_SPECD}\nf = M.create_autospec({spec})\nf(1)\n{asked}.print()"
    assert _printed(source, capsys) == f"{answer}\n"


def test_an_autospecced_function_refuses_a_call_it_was_not_sent() -> None:
    source = "f = M.create_autospec(lambda item: item)\nf(1)\n"
    assert "Calls not found" in _refusal(f"{source}f.assert_has_calls([M.call(2)])")
    assert "assert_awaited" in _refusal(f"{source}f.assert_awaited()")


def test_an_autospecced_async_method_checks_what_was_awaited(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = f"""{_SPECD}
class Main:
    async def run(self):
        f = M.create_autospec(Shop().fetch, return_value=3)
        f(1).await_().print()
        f.assert_awaited_once_with(1).print()
        f.assert_has_awaits([M.call(1)]).print()
        f.assert_not_awaited()
Try(lambda: Async.run(Main().run())).except_(
    AssertionError, lambda e: "awaited".print()
).run()
"""
    assert _printed(source, capsys) == "3\nNone\nNone\nawaited\n"
