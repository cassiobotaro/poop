## ADDED Requirements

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
