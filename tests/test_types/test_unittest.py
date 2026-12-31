import sys
import unittest

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.unittest_ import Unittest

# The names `unittest.__all__` holds that ADRs 196 and 208 leave out.
_LEFT_OUT = {
    "TestSuite",
    "TextTestRunner",
    "TestLoader",
    "FunctionTestCase",
    "defaultTestLoader",
    "TextTestResult",
    "installHandler",
    "registerResult",
    "removeResult",
    "removeHandler",
    "addModuleCleanup",
    "doModuleCleanups",
    "enterModuleContext",
    "TestResult",
}

_STACK = """
class Stack(object):
    def __init__(self):
        self.items = []

    def push(self, x):
        self.items.append(x)
        return self

    def pop(self):
        return self.items.pop()

"""


def _run(source: str, capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str]:
    """The status `main` exits with, and what the program wrote to each stream."""
    with pytest.raises(SystemExit) as exc_info:
        Interpreter().run_source(source, "test_stack.py")
    out, err = capsys.readouterr()
    code = exc_info.value.code
    return (int(code) if isinstance(code, int) else 1), out, err


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source, "test_stack.py")
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source, "test_stack.py")
    return str(exc_info.value)


def _case(body: str, *, verbosity: int = 1) -> str:
    return (
        f"class T(Unittest.TestCase):\n{body}\n\nUnittest.main(verbosity={verbosity})\n"
    )


def _one(line: str) -> str:
    """A program with one test whose body is `line`."""
    return _case(f"    def test_it(self):\n        {line}")


# --- the class ---


def test_unittest_mirrors_part_of_unittest_s_all() -> None:
    mirrored = {name for name in vars(Unittest) if is_message(name)}
    assert mirrored == {
        "TestCase",
        "IsolatedAsyncioTestCase",
        "SkipTest",
        "main",
        "mock",
        "skip",
        "skipIf",
        "skipUnless",
        "expectedFailure",
    }
    # `unittest.mock` is a module of the package, which `__all__` leaves out.
    assert mirrored - {"mock"} | _LEFT_OUT == set(unittest.__all__)


def test_every_assert_is_one_of_unittest_s() -> None:
    asserts = {name for name in vars(Unittest.TestCase) if name.startswith("assert")}
    pythons = {name for name in dir(unittest.TestCase) if name.startswith("assert")}
    # ADR 196 leaves these out: they watch `warnings` and `logging`.
    assert asserts == pythons - {
        "assertLogs",
        "assertNoLogs",
        "assertWarns",
        "assertWarnsRegex",
    }


def test_unittest_is_named_unittest(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Unittest.name().print()", capsys) == "Unittest\n"


def test_unittest_has_no_instances() -> None:
    assert (
        "TypeError: Unittest has no instances — send its functions to the "
        "class, as in Unittest.main()"
    ) in _refusal("Unittest()")


def test_import_unittest_is_refused() -> None:
    with pytest.raises(ValidationError, match="already in scope as Unittest"):
        Interpreter().run_source("import unittest")


# --- main ---


def test_main_runs_every_test_and_exits_0(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        _STACK
        + "class TestStack(Unittest.TestCase):\n"
        + "    def setUp(self):\n"
        + "        self.stack = Stack()\n\n"
        + "    def test_push_then_pop(self):\n"
        + "        self.assertEqual(self.stack.push(1).push(2).pop(), 2)\n\n"
        + "    def test_empty(self):\n"
        + "        self.assertRaises(IndexError, lambda: self.stack.pop())\n\n"
        + '"before".print()\n'
        + "Unittest.main(verbosity=2)\n"
    )
    code, out, err = _run(source, capsys)
    assert code == 0
    assert out == "before\n"
    assert err.startswith(
        "test_empty (TestStack.test_empty) ... ok\n"
        "test_push_then_pop (TestStack.test_push_then_pop) ... ok\n"
        "\n"
        "-----"
    )
    assert "Ran 2 tests in " in err
    assert err.endswith("\nOK\n")


def test_a_failure_shows_the_program_s_frames_and_exits_1(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, _, err = _run(_one("self.assertEqual([1, 2], [1, 3])"), capsys)
    assert code == 1
    assert (
        "======================================================================\n"
        "FAIL: test_it (T.test_it)\n"
        "----------------------------------------------------------------------\n"
        "Traceback (most recent call last):\n"
        '  File "test_stack.py", line 3, in test_it\n'
        "    self.assertEqual([1, 2], [1, 3])\n"
    ) in err
    assert "AssertionError: Lists differ: [1, 2] != [1, 3]\n" in err
    assert "unittest" not in err.split("Traceback")[1].split("AssertionError")[0]
    assert err.endswith("\nFAILED (failures=1)\n")


def test_an_error_is_told_apart_from_a_failure(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, _, err = _run(_one("1 / 0"), capsys)
    assert code == 1
    assert "ERROR: test_it (T.test_it)" in err
    assert "ZeroDivisionError: division by zero" in err
    assert err.endswith("\nFAILED (errors=1)\n")


def test_assert_from_poop_is_a_failure(capsys: pytest.CaptureFixture[str]) -> None:
    _, _, err = _run(_one('(1 == 2).assert_("nope")'), capsys)
    assert "FAIL: test_it (T.test_it)" in err
    assert "AssertionError: nope" in err


def test_no_tests_exits_5(capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = _run("Unittest.main()", capsys)
    assert code == 5
    assert err.endswith("\nNO TESTS RAN\n")


def test_skip_test(capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = _run(
        _case('    def test_it(self):\n        self.skipTest("later")', verbosity=2),
        capsys,
    )
    assert code == 0
    assert "test_it (T.test_it) ... skipped 'later'" in err
    assert err.endswith("\nOK (skipped=1)\n")


def test_skip_test_is_catchable_as_unittest_skip_test(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class T(Unittest.TestCase):\n"
        "    def test_it(self):\n"
        "        return Try(lambda: self.skipTest('x')).except_(\n"
        "            Unittest.SkipTest, lambda e: e.message().print()\n"
        "        ).run()\n\n"
        "Unittest.main()\n"
    )
    code, out, _ = _run(source, capsys)
    assert (code, out) == (0, "x\n")


def test_set_up_and_tear_down_run_around_each_test(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class T(Unittest.TestCase):\n"
        "    def setUp(self):\n"
        '        "up".print()\n\n'
        "    def tearDown(self):\n"
        '        "down".print()\n\n'
        "    def test_a(self):\n"
        '        "a".print()\n\n'
        "    def test_b(self):\n"
        '        "b".print()\n\n'
        "Unittest.main()\n"
    )
    _, out, _ = _run(source, capsys)
    assert out == "up\na\ndown\nup\nb\ndown\n"


def test_class_and_module_fixtures_run_once_around_the_tests(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # ADR 239: Python's runner calls each once, in this order.
    source = (
        'setUpModule = lambda: "module up".print()\n'
        'tearDownModule = lambda: "module down".print()\n\n'
        "class T(Unittest.TestCase):\n"
        "    @classmethod\n"
        "    def setUpClass(cls):\n"
        "        cls.shared = [1, 2]\n"
        '        "class up".print()\n\n'
        "    @classmethod\n"
        "    def tearDownClass(cls):\n"
        '        "class down".print()\n\n'
        "    def test_a(self):\n"
        "        self.assertEqual(self.shared, [1, 2])\n\n"
        "    def test_b(self):\n"
        "        self.assertIn(2, self.shared)\n\n"
        "Unittest.main()\n"
    )
    code, out, err = _run(source, capsys)
    assert (code, out) == (0, "module up\nclass up\nclass down\nmodule down\n")
    assert "Ran 2 tests" in err


def test_a_failing_class_fixture_is_reported_under_main(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class TestBroken(Unittest.TestCase):\n"
        "    @classmethod\n"
        "    def setUpClass(cls):\n"
        '        ValueError.raise_("no database")\n\n'
        "    def test_never(self):\n"
        '        "never".print()\n\n'
        "Unittest.main()\n"
    )
    code, out, err = _run(source, capsys)
    assert (code, out) == (1, "")
    assert "ERROR: setUpClass (__main__.TestBroken)" in err
    assert "ValueError: no database" in err


def test_a_skip_in_set_up_class_skips_the_class_and_super_reaches_the_base(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Base(Unittest.TestCase):\n"
        "    @classmethod\n"
        "    def setUpClass(cls):\n"
        "        super().setUpClass()\n"
        '        "base up".print()\n\n'
        "class TestChild(Base):\n"
        "    def test_a(self):\n"
        "        self.assertTrue(True)\n\n"
        "class TestSkipped(Unittest.TestCase):\n"
        "    @classmethod\n"
        "    def setUpClass(cls):\n"
        '        Unittest.SkipTest.raise_("no network")\n\n'
        "    def test_b(self):\n"
        "        self.fail()\n\n"
        "Unittest.main()\n"
    )
    code, out, err = _run(source, capsys)
    assert (code, out) == (0, "base up\n")
    assert "OK (skipped=1)" in err


def test_the_interpreter_s_main_module_is_put_back(
    capsys: pytest.CaptureFixture[str],
) -> None:
    import sys  # noqa: PLC0415 — read before and after the run

    before = sys.modules["__main__"]
    _run('setUpModule = lambda: "up".print()\nUnittest.main()\n', capsys)
    assert sys.modules["__main__"] is before


def test_each_test_has_its_own_instance(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class T(Unittest.TestCase):\n"
        "    def test_a(self):\n"
        "        self.seen = 1\n\n"
        "    def test_b(self):\n"
        '        self.has_attr("seen").print()\n\n'
        "Unittest.main()\n"
    )
    _, out, _ = _run(source, capsys)
    assert out == "False\n"


def test_tests_are_inherited_and_found_by_class_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Base(Unittest.TestCase):\n"
        "    def test_shared(self):\n"
        "        self.assertTrue(True)\n\n"
        "class Child(Base):\n"
        "    def test_own(self):\n"
        "        self.assertFalse(False)\n\n"
        "    def helper(self):\n"
        "        return 1\n\n"
        "Unittest.main(verbosity=2)\n"
    )
    _, _, err = _run(source, capsys)
    assert err.startswith(
        "test_shared (Base.test_shared) ... ok\n"
        "test_own (Child.test_own) ... ok\n"
        "test_shared (Child.test_shared) ... ok\n"
    )


def test_failfast_stops_at_the_first_failure(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class T(Unittest.TestCase):\n"
        "    def test_a(self):\n"
        "        self.fail('first')\n\n"
        "    def test_b(self):\n"
        "        self.fail('second')\n\n"
        "Unittest.main(failfast=True)\n"
    )
    _, _, err = _run(source, capsys)
    assert "AssertionError: first" in err
    assert "second" not in err
    assert "Ran 1 test in " in err


def test_main_without_exit_answers_the_result(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class T(Unittest.TestCase):\n"
        "    def test_ok(self):\n"
        "        self.assertEqual(1, 1)\n\n"
        "    def test_bad(self):\n"
        "        self.assertEqual(1, 2)\n\n"
        "    def test_skip(self):\n"
        "        self.skipTest('why')\n\n"
        "result = Unittest.main(exit=False).result\n"
        "result.testsRun.print()\n"
        "result.wasSuccessful().print()\n"
        "result.failures.at(0).at(0).print()\n"
        "result.errors.len().print()\n"
        "result.skipped.at(0).at(1).print()\n"
        "result.print()\n"
        "Unittest.main(exit=False).print()\n"
    )
    out = _printed(source, capsys)
    assert out.startswith(
        "3\nFalse\ntest_bad (T.test_bad)\n0\nwhy\n"
        "<TestResult run=3 errors=0 failures=1>\n"
    )


def test_verbosity_must_be_an_int() -> None:
    assert "#main's verbosity must be an int, got a str" in _refusal(
        'Unittest.main(verbosity="loud")'
    )


# --- the asserts ---

_PASSING = (
    "self.assertEqual([1, 2], [1, 2])",
    "self.assertNotEqual(1, 2)",
    "self.assertTrue([1])",
    "self.assertFalse(0)",
    "self.assertIsNone(None)",
    "self.assertIsNotNone(1)",
    "self.assertIn(2, [1, 2])",
    "self.assertNotIn(3, [1, 2])",
    'self.assertIsInstance("a", str)',
    'self.assertIsInstance("a", (int, str))',
    "self.assertNotIsInstance(1, str)",
    "self.assertAlmostEqual(0.1 + 0.2, 0.3)",
    "self.assertAlmostEqual(1.0, 1.04, delta=0.05)",
    "self.assertNotAlmostEqual(1.0, 1.1, places=2)",
    "self.assertGreater(2, 1)",
    "self.assertGreaterEqual(2, 2)",
    "self.assertLess(1, 2)",
    "self.assertLessEqual(2, 2)",
    "self.assertCountEqual([1, 2, 2], [2, 1, 2])",
    "self.assertSequenceEqual([1, 2], (1, 2))",
    "self.assertListEqual([1], [1])",
    "self.assertTupleEqual((1,), (1,))",
    "self.assertSetEqual({1, 2}, {2, 1})",
    'self.assertDictEqual({"a": 1}, {"a": 1})',
    'self.assertMultiLineEqual("a\\nb", "a\\nb")',
    'self.assertRegex("abc", "b+")',
    'self.assertRegex("abc", Re.compile("^a"))',
    'self.assertNotRegex("abc", "z")',
    'self.assertStartsWith("abc", "ab")',
    'self.assertNotStartsWith("abc", "b")',
    'self.assertEndsWith("abc", "bc")',
    'self.assertNotEndsWith("abc", "b")',
    "self.assertIs(None, None)",
    "self.assertIsNot([], [])",
    "self.assertIsSubclass(KeyError, LookupError)",
    "self.assertIsSubclass(KeyError, (str, LookupError))",
    "self.assertNotIsSubclass(str, int)",
    'self.assertHasAttr("a", "upper")',
    'self.assertHasAttr(self, "test_it")',
    'self.assertNotHasAttr("a", "nope")',
)


@pytest.mark.parametrize("line", _PASSING)
def test_an_assert_that_holds_passes(
    line: str, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = _run(_one(line), capsys)
    assert code == 0, err


def test_assert_is_compares_the_objects_themselves(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, _, err = _run(_one("xs = [1]\n        self.assertIs(xs, xs)"), capsys)
    assert code == 0, err


_FAILING = (
    ("self.assertEqual(1, 2)", "AssertionError: 1 != 2"),
    ('self.assertEqual(1, 2, "numbers")', "AssertionError: 1 != 2 : numbers"),
    ("self.assertTrue(0)", "AssertionError: 0 is not true"),
    ("self.assertFalse(1)", "AssertionError: 1 is not false"),
    ("self.assertIsNone([1])", "AssertionError: [1] is not None"),
    ("self.assertIsNotNone(None)", "AssertionError: unexpectedly None"),
    ("self.assertIn(3, [1, 2])", "AssertionError: 3 not found in [1, 2]"),
    (
        'self.assertIsInstance("a", int)',
        "AssertionError: 'a' is not an instance of <class 'int'>",
    ),
    (
        "self.assertIsSubclass(str, int)",
        "AssertionError: <class 'str'> is not a subclass of <class 'int'>",
    ),
    (
        "self.assertIsSubclass(str, (int, bytes))",
        "AssertionError: <class 'str'> is not a subclass of any of "
        "(<class 'int'>, <class 'bytes'>)",
    ),
    ("self.assertIsSubclass(1, int)", "AssertionError: 1 is not a class"),
    (
        "self.assertNotIsSubclass(KeyError, (str, LookupError))",
        "AssertionError: <class 'KeyError'> is a subclass of <class 'LookupError'>",
    ),
    (
        'self.assertHasAttr("a", "nope")',
        "AssertionError: 'str' object has no attribute 'nope'",
    ),
    (
        'self.assertHasAttr(T, "nope")',
        "AssertionError: type object 'T' has no attribute 'nope'",
    ),
    (
        'self.assertNotHasAttr("a", "upper")',
        "AssertionError: 'str' object has unexpected attribute 'upper'",
    ),
    ("self.assertGreater(1, 2)", "AssertionError: 1 not greater than 2"),
    ("self.assertAlmostEqual(1.0, 1.1)", "AssertionError: 1.0 != 1.1 within 7 places"),
    (
        'self.assertRegex("abc", "z")',
        "AssertionError: Regex didn't match: 'z' not found in 'abc'",
    ),
    (
        "self.assertRaises(ValueError, lambda: 1)",
        "AssertionError: ValueError not raised",
    ),
    (
        "self.assertRaises((ValueError, KeyError), lambda: 1)",
        "AssertionError: ValueError or KeyError not raised",
    ),
    (
        'self.assertRaisesRegex(ValueError, "x", lambda: ValueError.raise_("y"))',
        'AssertionError: "x" does not match "y"',
    ),
    ('self.fail("why")', "AssertionError: why"),
    ("self.fail()", "AssertionError: None\n"),
)


@pytest.mark.parametrize(("line", "sentence"), _FAILING)
def test_an_assert_that_fails_says_cpython_s_sentence(
    line: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = _run(_one(line), capsys)
    assert code == 1
    assert "FAIL: test_it (T.test_it)" in err
    assert sentence in err


def test_assert_raises_answers_the_caught_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _one(
        'e = self.assertRaisesRegex(ValueError, "ba", lambda: ValueError.raise_("bad"))'
        "\n        e.message().print()"
        "\n        self.assertRaises(KeyError, lambda d: d.at('x'), {}).kind().print()"
    )
    code, out, _ = _run(source, capsys)
    assert (code, out) == (0, "bad\nKeyError\n")


def test_assert_raises_lets_another_error_through(
    capsys: pytest.CaptureFixture[str],
) -> None:
    _, _, err = _run(_one("self.assertRaises(KeyError, lambda: 1 / 0)"), capsys)
    assert "ERROR: test_it (T.test_it)" in err
    assert "ZeroDivisionError: division by zero" in err


def test_max_diff_and_long_message_are_read_off_the_case(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _case(
        "    maxDiff = None\n"
        "    longMessage = False\n\n"
        "    def test_it(self):\n"
        '        self.assertEqual(1, 2, "only this")'
    )
    _, _, err = _run(source, capsys)
    assert "AssertionError: only this\n" in err


def test_max_diff_cuts_a_long_diff(capsys: pytest.CaptureFixture[str]) -> None:
    source = _case(
        "    def test_it(self):\n"
        "        self.maxDiff = 10\n"
        "        self.assertEqual([1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5, 7])"
    )
    _, _, err = _run(source, capsys)
    assert "Diff is " in err
    assert "self.maxDiff to None" in err


_REFUSED = (
    ("self.assertEqual(1, 1, 5)", "#assertEqual's msg must be a str, got an int"),
    (
        "self.assertRegex('a', 5)",
        "#assertRegex's expected_regex must be a str or a Pattern, got an int",
    ),
    (
        "self.assertRaises(5, lambda: 1)",
        "#assertRaises's expected_exception must be an exception class or a tuple of them, got an int",
    ),
    (
        "self.assertRaises(ValueError)",
        "#assertRaises needs a block that raises, as in self.assertRaises(ZeroDivisionError, lambda: 1 / 0)",
    ),
    ("self.assertIsInstance(1, 5)", "#assertIsInstance expects a class, got an int"),
)


@pytest.mark.parametrize(("line", "sentence"), _REFUSED)
def test_a_wrong_argument_is_refused_in_poop_s_words(
    line: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    _, _, err = _run(_one(line), capsys)
    assert "ERROR: test_it (T.test_it)" in err
    assert f"TypeError: {sentence}" in err


def test_a_case_can_be_sent_its_asserts_outside_main(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "class T(Unittest.TestCase):\n    pass\n\n"
        "T().assertEqual(1, 1).print()\n"
        "Try(lambda: T().assertEqual(1, 2)).except_(\n"
        "    AssertionError, lambda e: e.message().print()\n"
        ").run()\n"
        "T.maxDiff.print()\n",
        capsys,
    )
    assert out == "None\n1 != 2\n640\n"


def test_skip_and_expected_failure_mark_tests(
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = (
        '    test_a = Unittest.skip("later")(lambda self: self.fail())\n'
        '    test_b = Unittest.skipIf(True, "on CI")(lambda self: self.fail())\n'
        '    test_c = Unittest.skipUnless(True, "never")(lambda self: None)\n'
        "\n"
        "    def test_d(self):\n"
        "        self.assertEqual(1, 2)\n"
        "\n"
        "    test_d = Unittest.expectedFailure(test_d)\n"
        "    test_e = Unittest.expectedFailure(lambda self: None)"
    )
    code, _, err = _run(_case(body, verbosity=2), capsys)
    assert code == 1
    assert "test_a (T.test_a) ... skipped 'later'" in err
    assert "test_b (T.test_b) ... skipped 'on CI'" in err
    assert "test_c (T.test_c) ... ok" in err
    assert "test_d (T.test_d) ... expected failure" in err
    assert "test_e (T.test_e) ... unexpected success" in err
    assert "FAILED (skipped=2, expected failures=1, unexpected successes=1)" in err


def test_skip_skips_a_whole_case(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class T(Unittest.TestCase):\n"
        "    def test_it(self):\n"
        "        self.fail()\n"
        "\n"
        "\n"
        'T = Unittest.skip("whole")(T)\n'
        "Unittest.main(verbosity=2)\n"
    )
    code, _, err = _run(source, capsys)
    assert code == 0
    assert "test_it (T.test_it) ... skipped 'whole'" in err


def test_marks_stack_on_a_test_already_marked(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The outer mark keeps the inner one: a skip's reason wins over none, and
    # a test expected to fail stays expected to fail.
    body = (
        '    test_f = Unittest.skip("both")(Unittest.expectedFailure('
        "lambda self: self.fail()))\n"
        "    test_g = Unittest.expectedFailure(Unittest.skip("
        '"inner")(lambda self: self.fail()))\n'
        "    test_h = Unittest.expectedFailure(Unittest.expectedFailure("
        "lambda self: self.fail()))"
    )
    code, _, err = _run(_case(body, verbosity=2), capsys)
    assert code == 0
    assert "test_f (T.test_f) ... skipped 'both'" in err
    assert "test_g (T.test_g) ... skipped 'inner'" in err
    assert "test_h (T.test_h) ... expected failure" in err
    assert "OK (skipped=2, expected failures=1)" in err


def test_a_result_s_repr_is_its_summary(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class T(Unittest.TestCase):\n"
        "    def test_bad(self):\n"
        "        self.assertEqual(1, 2)\n\n"
        "result = Unittest.main(exit=False).result\n"
        "result.repr().print()\n"
        "(result.repr() == str(result)).print()\n"
    )
    out = _printed(source, capsys)
    assert out == "<TestResult run=1 errors=0 failures=1>\nTrue\n"


def test_a_run_with_no_main_module_leaves_none_behind(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Embedded, Python may have no `__main__`: the run stands the program in
    # as one, and takes it away again after.
    monkeypatch.delitem(sys.modules, "__main__")
    source = (
        "class T(Unittest.TestCase):\n"
        "    def test_ok(self):\n"
        "        self.assertEqual(1, 1)\n\n"
        'setUpModule = lambda: "module set up".print()\n'
        "Unittest.main(exit=False).result.testsRun.print()\n"
    )
    out = _printed(source, capsys)
    assert out == "module set up\n1\n"
    assert "__main__" not in sys.modules


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        ("Unittest.skip(5)", "#skip's reason must be a str, got an int"),
        (
            "Unittest.skip('x')(5)",
            "#skip expects a test or a TestCase class, got an int",
        ),
        (
            "Unittest.expectedFailure(Unittest.TestCase)",
            "#expectedFailure expects a test, got the class TestCase",
        ),
    ],
)
def test_skip_refusals(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


# --- subTest ---


def _sub(manager: str, body: str) -> str:
    return f"With(lambda: {manager}).do(lambda _: {body})"


def test_a_failing_subtest_is_reported_alone(
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = _sub("self.subTest(n=n)", "self.assertEqual(n % 2, 0)")
    status, _, err = _run(_one(f"[2, 3, 4, 5].do(lambda n: {body})"), capsys)
    assert status == 1
    assert "FAIL: test_it (T.test_it) (n=3)\n" in err
    assert "FAIL: test_it (T.test_it) (n=5)\n" in err
    assert "(n=4)" not in err
    assert "Ran 1 test in" in err
    assert err.endswith("FAILED (failures=2)\n")


@pytest.mark.parametrize(
    ("manager", "body", "reported"),
    [
        (
            'self.subTest("odd", n=3)',
            "self.fail()",
            "FAIL: test_it (T.test_it) [odd] (n=3)",
        ),
        ("self.subTest()", "self.fail()", "FAIL: test_it (T.test_it) (<subtest>)"),
        ("self.subTest(xs=[1])", "1 / 0", "ERROR: test_it (T.test_it) (xs=[1])"),
        (
            "self.subTest(a=1)",
            _sub("self.subTest(b=2)", "self.fail()"),
            "FAIL: test_it (T.test_it) (b=2, a=1)",
        ),
    ],
)
def test_a_subtest_is_named_as_python_names_it(
    manager: str, body: str, reported: str, capsys: pytest.CaptureFixture[str]
) -> None:
    status, _, err = _run(_one(_sub(manager, body)), capsys)
    assert status == 1
    assert f"{reported}\n" in err


def test_a_skipped_subtest_leaves_the_test_running(
    capsys: pytest.CaptureFixture[str],
) -> None:
    line = f'{_sub("self.subTest(n=1)", "self.skipTest('n')")}; "on".print()'
    status, out, err = _run(_one(line), capsys)
    assert (status, out) == (0, "on\n")
    assert err.endswith("OK (skipped=1)\n")


def test_failfast_stops_at_the_first_failing_subtest(
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = _sub("self.subTest(n=n)", "self.fail()")
    source = _one(f"[1, 2].do(lambda n: {body})").replace(
        "verbosity=1", "failfast=True"
    )
    _, _, err = _run(source, capsys)
    assert "(n=1)" in err
    assert "(n=2)" not in err


def test_a_subtest_outside_a_run_lets_the_failure_through(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class T(Unittest.TestCase):\n"
        "    def __init__(self):\n"
        "        self.x = 1\n"
        f"Try(lambda: {_sub('T().subTest(n=1)', '1 / 0')})"
        '.except_(ZeroDivisionError, lambda e: "through".print()).run()\n'
    )
    assert _printed(source, capsys) == "through\n"


def test_a_case_is_made_for_the_test_it_names(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Python's loader hands each case its test's name, and so does POOP's."""
    source = """
class T(Unittest.TestCase):
    def __init__(self, methodName="runTest"):
        super().__init__(methodName)
        methodName.print()

    def test_it(self):
        "Holds."

T("test_it").shortDescription().print()
T("test_that")
"""
    with pytest.raises(ExecutionError, match="no such test method in T: test_that"):
        Interpreter().run_source(source, "test_stack.py")
    assert capsys.readouterr().out == "test_it\nHolds.\n"


# --- async tests ---


@pytest.mark.parametrize(
    ("body", "message"),
    [
        (
            "    def asyncSetUp(self): 5\n    def test_a(self): 1",
            "asyncSetUp answered none, which cannot be awaited — write it as async def",
        ),
        (
            "    def test_a(self): self.addAsyncCleanup(lambda: 5)",
            "addAsyncCleanup's block answered an int, which cannot be awaited",
        ),
        (
            "    async def test_a(self): self.enterAsyncContext(5).await_()",
            "int does not support the asynchronous context manager protocol",
        ),
        (
            "    async def test_a(self): self.addCleanup(5)",
            "#addCleanup expects a block, got an int",
        ),
    ],
)
def test_an_async_case_refuses_what_it_cannot_await(
    body: str, message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"class T(Unittest.IsolatedAsyncioTestCase):\n{body}\nUnittest.main()"
    code, _, err = _run(source, capsys)
    assert code == 1
    assert message in err


def test_a_cleanup_of_a_case_nothing_runs_is_not_sent(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "case = Unittest.IsolatedAsyncioTestCase()\n"
        'case.addCleanup(lambda: "sent".print())\n'
        'case.addAsyncCleanup(lambda: "sent".print())\n'
    )
    assert _printed(source, capsys) == ""
