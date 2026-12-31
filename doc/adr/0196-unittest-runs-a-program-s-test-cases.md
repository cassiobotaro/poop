# 196. Unittest runs a program's test cases

Date: 2026-12-09

## Status

Accepted

Amended by [208. A decorator a mirror holds answers a block a program sends the target](0208-a-decorator-a-mirror-holds-answers-a-block-a-program-sends-the-target.md)

Amended by [239. Unittest runs class and module fixtures](0239-unittest-runs-class-and-module-fixtures.md)

Amended by [324. subTest answers a manager With enters](0324-subtest-answers-a-manager-with-enters.md)

Amended by [334. Every mirror's object sends itself what a program overrides](0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)

Amended by [347. Unittest holds IsolatedAsyncioTestCase](0347-unittest-holds-isolatedasynciotestcase.md)

Amended by [362. Unittest holds mock](0362-unittest-holds-mock.md)

## Context

A POOP program cannot test itself the way a Python program does: `import unittest` is refused (ADR 9), and `obj.assert_()` stops the program at the first failure, with no report of the rest.

The project owner was asked whether POOP should mirror `unittest`, with a `TestCase` that holds `assertEqual`, `assertRaises` and the other asserts, tests as methods whose names begin with `test`, and a `main` that runs them all. The owner chose it.

Three things POOP lacks shape the mirror. A decorator is refused, but for `dataclass` (ADRs 18 and 125), so `skip`, `skipIf`, `skipUnless` and `expectedFailure` cannot be applied. A `with` statement is refused, so `assertRaises` as a context manager is written as a block. And a POOP program is no module, so `main` cannot be handed one.

`unittest` already reports failures, counts them, times the run and words every assert's sentence, with a diff where two values differ. Rewriting any of that in POOP would drift from what a Python reader expects to see.

## Decision

`Unittest` is injected into every program beside the other injected classes. It has no instances. It is built as `Subprocess` is (ADR 194).

- `Unittest.TestCase` is a class a program subclasses, as in Python. A test is a method whose name begins with `test`; `setUp` and `tearDown` run around each test, and each test runs on a fresh instance.
- Its asserts are `unittest.TestCase`'s, under its names and with its parameters: `assertEqual`, `assertNotEqual`, `assertTrue`, `assertFalse`, `assertIs`, `assertIsNot`, `assertIsNone`, `assertIsNotNone`, `assertIn`, `assertNotIn`, `assertIsInstance`, `assertNotIsInstance`, `assertAlmostEqual`, `assertNotAlmostEqual`, `assertGreater`, `assertGreaterEqual`, `assertLess`, `assertLessEqual`, `assertCountEqual`, `assertSequenceEqual`, `assertListEqual`, `assertTupleEqual`, `assertSetEqual`, `assertDictEqual`, `assertMultiLineEqual`, `assertRegex`, `assertNotRegex`, `assertStartsWith`, `assertNotStartsWith`, `assertEndsWith`, `assertNotEndsWith`, `assertRaises`, `assertRaisesRegex`, `fail` and `skipTest`, with `maxDiff` and `longMessage` read off the case.
- An assert converts its operands to Python values and hands them to a native `unittest.TestCase` whose `failureException` is POOP's `AssertionError`. The sentence and the diff are CPython's, and a failure is caught as `AssertionError`, as one `assert_` raises. `assertIs`, `assertIsNot` and `assertIsInstance` compare the POOP objects themselves, since conversion builds a new `list` for every `List`.
- `assertRaises(exc, block, *args)` and `assertRaisesRegex(exc, regex, block, *args)` take a block and answer the error it raised, wrapped as a `Try` handler is handed it, so a test can read its `message()`. A call with no block is refused and shows the block form. Python answers `None` from the callable form, and a context manager from the other; POOP has neither use for `None` nor a `with` statement.
- `Unittest.main(*, exit=True, verbosity=1, failfast=False)` finds every subclass of `TestCase` among the program's own names, as Python's finds them in `__main__`, and runs them with CPython's `TextTestRunner`, writing to standard error. Tests are ordered as Python orders them: classes by the name they are bound to, methods by name. It exits with CPython's status: 0, 1 when a test failed, 5 when none ran. With `exit=False` it answers a `TestProgram` whose `result` answers `testsRun`, `failures`, `errors`, `skipped` and `wasSuccessful()`.
- A test is named by the program's class alone, `test_sum (TestSum.test_sum)`: CPython's `__main__.` would name a module the program does not have.
- A failure's traceback is the uncaught report's (ADR 93), through `Traceback`'s formatting (ADR 190): the program's frames only, never the runner's.
- `SkipTest` is mirrored as ADR 34 mirrors the builtins, and is an attribute of `Unittest`.

Left out: the decorators `skip`, `skipIf`, `skipUnless` and `expectedFailure`, which POOP cannot apply; `TestSuite`, `TestLoader`, `TextTestRunner`, `TextTestResult`, `TestResult`, `FunctionTestCase` and `defaultTestLoader`, the runner's machinery, which `main` drives; `IsolatedAsyncioTestCase`, whose event loop `Async` keeps out (ADR 128); the signal handlers and the module cleanups; `main`'s `argv`, since the words after a program reach it only through `Argparse` (ADR 143), and its `module`, `defaultTest`, `testRunner`, `testLoader`, `buffer`, `catchbreak`, `warnings`, `tb_locals` and `durations`; and, on `TestCase`, `setUpClass`, `tearDownClass`, `addCleanup`, `subTest`, `assertWarns`, `assertLogs` and the asserts `unittest` deprecated.

## Consequences

- A POOP program can carry its own tests and run them with `poop test_x.py`, and a script can branch on the status.
- Running a test file prints what a Python test file prints, but for the class names, which drop `__main__.`.
- `import unittest` is answered with `import is forbidden — unittest is already in scope as Unittest, as in class TestSum(Unittest.TestCase)`. The general sentence lists `Unittest` among the injected names.
- A program's own class named `Unittest` is refused as a shadow of an injected name.
- `tests/test_types/test_unittest.py` holds `Unittest` to `unittest.__all__`, minus the names listed as left out, and every assert to a method of `unittest.TestCase`.
