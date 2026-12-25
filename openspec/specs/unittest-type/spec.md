# unittest-type Specification

## Purpose

Unittest, the injected class mirroring TestCase, SkipTest and main of Python's unittest module.

## Requirements

### Requirement: Unittest is reachable and has no instances
`Unittest` SHALL be in scope in every program with no import, SHALL answer
`Unittest` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Unittest.name().print()`
- **THEN** it prints `Unittest`

#### Scenario: Instantiating it
- **WHEN** a program runs `Unittest()`
- **THEN** a `TypeError` is raised reading `Unittest has no instances — send its functions to the class, as in Unittest.main()`

### Requirement: main runs every test of the program's test cases
`Unittest.main()` SHALL run every method whose name begins with `test` of
every subclass of `Unittest.TestCase` the program binds, each on a fresh
instance between `setUp` and `tearDown`, report to standard error as CPython's
`TextTestRunner` does, and exit with 0 when every test passed, 1 when one
failed and 5 when none ran.

#### Scenario: Every test passes
- **WHEN** a program defines `class T(Unittest.TestCase)` with `def test_it(self): self.assertEqual(1, 1)` and runs `Unittest.main()`
- **THEN** standard error ends with `OK` and the program exits with 0

#### Scenario: A test fails
- **WHEN** the test runs `self.assertEqual(1, 2)`
- **THEN** standard error holds `FAIL: test_it (T.test_it)`, a traceback of the program's frames and `AssertionError: 1 != 2`, and the program exits with 1

#### Scenario: No test
- **WHEN** a program with no test case runs `Unittest.main()`
- **THEN** standard error ends with `NO TESTS RAN` and the program exits with 5

#### Scenario: Not exiting
- **WHEN** a program runs `Unittest.main(exit=False).result.wasSuccessful().print()` after one passing test
- **THEN** it prints `True` and goes on

### Requirement: The asserts are CPython's
Each assert of `TestCase` SHALL answer none when it holds and SHALL raise
`AssertionError` with CPython's sentence when it does not.

#### Scenario: Two lists differ
- **WHEN** a test runs `self.assertEqual([1, 2], [1, 3])`
- **THEN** the failure reads `AssertionError: Lists differ: [1, 2] != [1, 3]` followed by CPython's diff

#### Scenario: assertRaises answers the error
- **WHEN** a test runs `self.assertRaises(ZeroDivisionError, lambda: 1 / 0).message().print()`
- **THEN** it prints `division by zero`

#### Scenario: assertRaises without a block
- **WHEN** a test runs `self.assertRaises(ValueError)`
- **THEN** a `TypeError` is raised reading `#assertRaises needs a block that raises, as in self.assertRaises(ZeroDivisionError, lambda: 1 / 0)`

#### Scenario: Skipping a test
- **WHEN** a test runs `self.skipTest("later")`
- **THEN** the test is reported as skipped and the program exits with 0

### Requirement: skip, skipIf, skipUnless and expectedFailure are sent the test
`skip(reason)`, `skipIf(condition, reason)` and `skipUnless(condition,
reason)` SHALL answer a block that, sent a test, answers it marked skipped, and,
sent a `TestCase` class, answers the class with every test skipped.
`expectedFailure(test)` SHALL answer the test marked as expected to fail. The
runner SHALL report each as Python's does.

#### Scenario: A skipped test
- **WHEN** a test case holds `test_a = Unittest.skip("later")(lambda self: self.fail())` and the program runs `Unittest.main(verbosity=2)`
- **THEN** standard error holds `test_a (T.test_a) ... skipped 'later'`

#### Scenario: An expected failure
- **WHEN** a test case holds `test_b = Unittest.expectedFailure(lambda self: self.fail())` and the program runs `Unittest.main(verbosity=2)`
- **THEN** standard error holds `test_b (T.test_b) ... expected failure`

#### Scenario: A reason of another kind
- **WHEN** a program runs `Unittest.skip(5)`
- **THEN** a `TypeError` is raised reading `#skip's reason must be a str, got an int`

### Requirement: Class and module fixtures run around the tests
A `@classmethod` `setUpClass` and `tearDownClass` on a `TestCase` subclass
SHALL run once before and after that class's tests, and blocks bound to
`setUpModule` and `tearDownModule` in the program SHALL run once before and
after the run, as CPython's do. A failure in one SHALL be reported as
CPython reports it, and a `SkipTest` raised in `setUpClass` SHALL skip the
class.

#### Scenario: Run once around the class
- **WHEN** a test case's `setUpClass` prints `up`, its two tests pass, and its `tearDownClass` prints `down`
- **THEN** standard output reads `up` then `down`, once each, and the run reports `Ran 2 tests`

#### Scenario: A failing class fixture
- **WHEN** `setUpClass` raises `ValueError("no database")`
- **THEN** the class's tests do not run and the report reads `ERROR: setUpClass (__main__.TestBroken)`

### Requirement: subTest reports a failure alone
`subTest(msg, **params)` SHALL answer a context manager for `With`. A failure
in its body SHALL be reported under the test's name, the message and the
parameters, as CPython reports it, and the test SHALL go on. In a case no
runner is running, the failure SHALL pass through, as in Python.

#### Scenario: One of three fails
- **WHEN** a test runs `[2, 3, 4].do(lambda n: With(lambda: self.subTest(n=n)).do(lambda _: self.assertEqual(n % 2, 0)))`
- **THEN** standard error holds `FAIL: test_even (T.test_even) (n=3)` and ends with `FAILED (failures=1)`, and the program exits with 1

#### Scenario: A message
- **WHEN** the manager is `self.subTest("odd", n=3)`
- **THEN** the failure is named `test_even (T.test_even) [odd] (n=3)`
